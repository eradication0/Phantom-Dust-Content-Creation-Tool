"""Joint animations: runs of ALR animation chunks (id 5), as the stage file holds them in two places.

- Object animations (OA): object definition words +0x0C..+0x17, one run per state; played when the object is in
  that state (Storm Refinery's ... the pieces of a broken container fall). Each track moves one joint of that
  state's model.
- Animation blobs: header word 0xF4 (u32 count, then u32 length + bytes per blob); an MD00 pair names a blob for
  its model (`Stage_ResolveMd00Models` 0xBE3D0 hands the model the blob's first chunk).

Track (chunk payload, 0x18-byte header): f32 length (frames), u16 joint, u16 rotation key size, u32 translation
keys, u32 rotation keys, u32 scale keys, u16 channel codes (low byte rotation axes, high byte translation axes; 0 =
X Y Z), u16 translation key size (0 = 16). Keys: translation and scale f32 frame + 3 f32; rotation u16 frame + 3 s16
Euler angles. Every track in every stage file uses codes 0, rotation keys of 8 bytes and translation keys of 16
(survey of the 21 stage files, Xbox and PC identical).

How the game samples a track (Xbox `sub_14E760`, the only ALR chunk-5 sampler besides 0x14DE40, both convert
rotation keys with 0x1540B0): for each channel it finds the two keys around the time (wrapping by the length),
interpolates translation and scale linearly, and turns both rotation keys into quaternions (0x1540B0: half angles
from a sine table indexed by (units >> 1) & 0x7FFF, so one unit is pi / 16384 radians; rotation X, then Y, then Z)
and slerps them (0x153E20). A translation key is the joint's whole local position (frame 0 = the joint's rest
position), not an offset; axes a track does not key keep the joint's rest value.

Not quaternions: the rotation words are Euler angles. (An earlier reader of this add-on took them for quaternion
x, y, z; the numbers survived a round trip only because the writer copied them back unchanged.)
"""
import math
import struct

# quaternion (w, x, y, z) of Rz Ry Rx, slerp, 4x4 product, matrix of (q, t, s): the character animation's own
from .character import _q_from_euler as euler_quat, _slerp as slerp, mul, quat_matrix  # noqa: F401

ANIMATION = 5
END = struct.pack('<II', 0, 8)
UNIT = math.pi / 16384.0          # one rotation unit in radians


def read_run(b, off, end=None):
    """Tracks of the run at `off` (until a chunk that is not an animation chunk): list of dict(joint, length,
    T=[(frame, x, y, z)], R=[(frame, rx, ry, rz) radians], S=[(frame, x, y, z)])."""
    end = len(b) if end is None else end
    out, j = [], off
    while j + 8 <= end:
        cid, size = struct.unpack_from('<Ii', b, j)
        if cid != ANIMATION or size < 8:
            break
        p = j + 8
        length, joint, rks, nt, nr, ns, codes, tks = struct.unpack_from('<fHHIIIHH', b, p)
        tks = tks or 16
        if codes != 0 or rks != 8 or tks != 16:
            raise ValueError('track at %#x: channel codes %#x, key sizes %d/%d (not in any stage file)'
                             % (j, codes, tks, rks))
        q = p + 0x18
        T = [struct.unpack_from('<4f', b, q + 16 * k) for k in range(nt)]
        q += 16 * nt
        R = []
        for k in range(nr):
            f, x, y, z = struct.unpack_from('<Hhhh', b, q + 8 * k)
            R.append((float(f), x * UNIT, y * UNIT, z * UNIT))
        q = p + 0x18 + ((16 * nt + 8 * nr + 3) & ~3)
        S = [struct.unpack_from('<4f', b, q + 16 * k) for k in range(ns)]
        out.append(dict(joint=joint, length=length, T=T, R=R, S=S))
        j += size
    return out


def _angle_units(a):
    u = int(round(a / UNIT))
    return ((u + 32768) % 65536) - 32768


def write_run(tracks):
    """Bytes of a run (end chunk {0, 8} included) from tracks as read_run returns them."""
    out = bytearray()
    for t in tracks:
        T, R, S = list(t['T']), list(t['R']), list(t.get('S') or [])
        frames = [k[0] for k in T] + [k[0] for k in R] + [k[0] for k in S]
        length = float(t.get('length', max(frames + [0.0])))
        body = b''.join(struct.pack('<4f', *k) for k in T)
        body += b''.join(struct.pack('<H3h', int(round(k[0])), *(_angle_units(a) for a in k[1:4])) for k in R)
        body += b'\0' * (-len(body) % 4)
        body += b''.join(struct.pack('<4f', *k) for k in S)
        out += struct.pack('<IIfHHIIIHH', ANIMATION, 8 + 0x18 + len(body), length, t['joint'], 8, len(T), len(R),
                           len(S), 0, 16) + body
    return bytes(out + END)


# ---------------------------------------------------------------- sampling (as the game does)

def _bracket(keys, time):
    if time <= keys[0][0] or len(keys) == 1:
        return keys[0], keys[0], 0.0
    for k in range(1, len(keys)):
        if time < keys[k][0]:
            a, b = keys[k - 1], keys[k]
            return a, b, (time - a[0]) / ((b[0] - a[0]) or 1.0)
    return keys[-1], keys[-1], 0.0


def sample(track, time):
    """(translation or None, quaternion (w, x, y, z) or None, scale or None) of a track at `time` (frames)."""
    out = []
    for name in ('T', 'S'):
        keys = track[name]
        if not keys:
            out.append(None)
            continue
        a, b, t = _bracket(keys, time)
        out.append(tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3)))
    rot = None
    if track['R']:
        a, b, t = _bracket(track['R'], time)
        rot = slerp(euler_quat(*a[1:4]), euler_quat(*b[1:4]), t)
    return out[0], rot, out[1]


# ---------------------------------------------------------------- 4x4 matrices (column vectors, nested lists)

def inverse_rigid(m):
    """Inverse of a rotation + translation (+ uniform-free scale ignored: the stage joints have scale 1)."""
    r = [[m[c][r] for c in range(3)] for r in range(3)]
    t = [-sum(r[i][k] * m[k][3] for k in range(3)) for i in range(3)]
    return [r[0] + [t[0]], r[1] + [t[1]], r[2] + [t[2]], [0.0, 0.0, 0.0, 1.0]]


def matrix_euler(m):
    """Game Euler angles (rx, ry, rz) of the rotation part of m (m = Rz * Ry * Rx)."""
    cy = math.hypot(m[0][0], m[1][0])
    ry = math.atan2(-m[2][0], cy)
    if cy > 1e-6:
        return math.atan2(m[2][1], m[2][2]), ry, math.atan2(m[1][0], m[0][0])
    return math.atan2(-m[1][2], m[1][1]), ry, 0.0


def matrix_euler_near(m, prev):
    """matrix_euler, but at the gimbal lock (Y near +-90 degrees, where only X - Z or X + Z is defined) the split
    nearest the previous key's angles `prev`: written again and again, the split no longer wanders (each cycle moved
    it a few units)."""
    rx, ry, rz = matrix_euler(m)
    if prev is None or math.hypot(m[0][0], m[1][0]) > 1e-2:
        return rx, ry, rz
    best, err = (rx, ry, rz), None
    for cand in ((rx - rz + prev[2], ry, prev[2]), (rx + rz - prev[2], ry, prev[2])):
        q = quat_matrix(euler_quat(*cand))
        e = max(abs(q[i][k] - m[i][k]) for i in range(3) for k in range(3))
        if e < 5e-4 and (err is None or e < err):
            best, err = cand, e
    return best


def joint_local(node, track=None, time=0.0):
    """A joint's local matrix: its rest values (node dict t, rot, scale), the track's channels over them."""
    t, q, s = (tuple(node['t']), euler_quat(*node['rot']), tuple(node['scale']))
    if track is not None:
        tt, tq, ts = sample(track, time)
        t, q, s = tt or t, tq or q, ts or s
    return quat_matrix(q, t, s)


def frames_of(track):
    """Every key frame of a track (all channels), sorted."""
    return sorted({k[0] for ch in ('T', 'R', 'S') for k in track[ch]})


# ---------------------------------------------------------------- keyed objects (moving objects)

MAX_FRAME = 65535                 # rotation keys hold their frame in a u16


def _quat_angle(a, b):
    d = abs(sum(x * y for x, y in zip(a, b)))
    return 2.0 * math.acos(min(1.0, d))


def euler_near(m, prev):
    """matrix_euler_near, choosing between the two Euler triples of one rotation ((x, y, z) and (x + pi, pi - y,
    z + pi), each angle within -pi..pi) the one nearer the previous key: keys that turn smoothly."""
    a = matrix_euler_near(m, prev)
    if prev is None:
        return a
    w = lambda v: math.atan2(math.sin(v), math.cos(v))
    b = (w(a[0] + math.pi), w(math.pi - a[1]), w(a[2] + math.pi))
    dist = lambda e: sum(abs(w(e[i] - prev[i])) for i in range(3))
    return a if dist(a) <= dist(b) else b


def thin_keys(track, tol_t=0.3, tol_r=0.004):
    """The track with the keys left out that the game's own interpolation (linear, slerp) gives back from their
    neighbours within tol_t (game units) / tol_r (radians): a sampled animation keeps only the keys it needs.
    Rotation keys turned into quaternions once (they were converted again for every check)."""
    out = dict(track)
    for ch in ('T', 'R', 'S'):
        keys = list(track[ch])
        if len(keys) <= 2:
            continue
        quats = [euler_quat(*k[1:4]) for k in keys] if ch == 'R' else None

        def off(ia, ic, im):
            a, c, m = keys[ia], keys[ic], keys[im]
            tm = (m[0] - a[0]) / ((c[0] - a[0]) or 1.0)
            if ch == 'R':
                return _quat_angle(slerp(quats[ia], quats[ic], tm), quats[im]) > tol_r
            return any(abs(a[i] + (c[i] - a[i]) * tm - m[i]) > tol_t for i in (1, 2, 3))

        kept = [0]
        for k in range(1, len(keys) - 1):
            ia = kept[-1]
            bad = ch == 'R' and _quat_angle(quats[ia], quats[k + 1]) > 2.0
            # every left-out key between the last kept one and the next must still be met
            for im in range(ia + 1, k + 1):
                if bad:
                    break
                bad = off(ia, k + 1, im)
            if bad:
                kept.append(k)
        kept.append(len(keys) - 1)
        out[ch] = [keys[i] for i in kept]
    return out


def matrix_quat(m):
    """Quaternion (w, x, y, z) of the rotation part of a 4x4 (nested lists, column vectors)."""
    tr = m[0][0] + m[1][1] + m[2][2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        return (0.25 * s, (m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s)
    if m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2
        return ((m[2][1] - m[1][2]) / s, 0.25 * s, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s)
    if m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2
        return ((m[0][2] - m[2][0]) / s, (m[0][1] + m[1][0]) / s, 0.25 * s, (m[1][2] + m[2][1]) / s)
    s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2
    return ((m[1][0] - m[0][1]) / s, (m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, 0.25 * s)


def adaptive_frames(pose, f0, f1, keyed=(), step=2, tol_t=0.15, tol_r=0.002):
    """The frames to sample a keyed object at: f0, f1 and its keyframes, then each span cut in half (at whole frames)
    for as long as the game's interpolation between its ends (linear, slerp) misses the pose at a quarter, half or
    three quarters of it by more than tol_t / tol_r (half thin_keys' tolerances, so thinning still has room); spans
    of `step` frames or less are not cut. pose(f): the 4x4 game-space matrix at frame f. Two keys minutes apart
    with a straight line between them: 3 samples, where every-2-frames sampling took thousands."""
    def check(a, b):
        ga, gb = pose(a), pose(b)
        qa, qb = matrix_quat(ga), matrix_quat(gb)
        if _quat_angle(qa, qb) > 2.0:      # more than ~115 degrees between the ends: slerp could go the short way
            return False
        for u in (0.25, 0.5, 0.75):
            f = a + (b - a) * u
            gm = pose(f)
            if any(abs(ga[i][3] + (gb[i][3] - ga[i][3]) * u - gm[i][3]) > tol_t for i in range(3)):
                return False
            if _quat_angle(slerp(qa, qb, u), matrix_quat(gm)) > tol_r:
                return False
        return True

    edges = sorted({float(f0), float(f1)} | {float(f) for f in keyed if f0 <= f <= f1})
    out = set(edges)
    stack = list(zip(edges, edges[1:]))
    while stack:
        a, b = stack.pop()
        if b - a <= step or check(a, b):
            continue
        m = float(round((a + b) / 2))
        if m <= a or m >= b:
            continue
        out.add(m)
        stack += [(a, m), (m, b)]
    return sorted(out)


def looped(track, cycle, max_frame=MAX_FRAME):
    """The track repeated every `cycle` frames up to max_frame (the game plays an object's animation once and holds
    its last frame: a loop is the cycle written again and again, 18 minutes at 60 fps). A cycle's end key is the
    next cycle's start."""
    cycle = float(cycle)
    n = max(1, int(max_frame // cycle))
    out = dict(track, length=float(n * cycle), T=[], R=[], S=[])
    for ch in ('T', 'R', 'S'):
        for k in range(n):
            for key in track[ch]:
                if key[0] >= cycle and k < n - 1:
                    continue
                f = key[0] + k * cycle
                if f <= max_frame:
                    out[ch].append((f,) + tuple(key[1:]))
    return out
