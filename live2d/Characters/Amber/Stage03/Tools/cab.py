"""Conversions between the fixed drawing plane, Blender meshes, the roof and the camera."""

from pathlib import Path
from mathutils import Vector
import numpy as np, json
from projection import P

X0 = 953.04
Y0 = 889.245


def local(x, y):
    return Vector(((x - X0) / 500, 0, (Y0 - y) / 500))


def co(mesh):
    a = np.zeros(3 * len(mesh.vertices), dtype="f")
    mesh.vertices.foreach_get("co", a)
    return a.reshape(-1, 3).astype(float)


def pixels(coords):
    return np.stack([X0 + coords[:, 0] * 500, Y0 - coords[:, 2] * 500], axis=1)


def triangles(mesh):
    a = np.zeros(len(mesh.loops), dtype="i")
    mesh.loops.foreach_get("vertex_index", a)
    return a.reshape(-1, 3)


def sample(mesh, points):
    rest = pixels(co(mesh))
    tri = triangles(mesh)
    a, b, c = rest[tri].transpose(1, 0, 2)

    def cross(a, b):
        return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]

    den = cross(b - a, c - a)
    weights = np.zeros((len(points), len(rest)))
    for i, p in enumerate(points):
        u = cross(b - p, c - p) / den
        v = cross(c - p, a - p) / den
        w = 1 - u - v
        q = np.minimum(np.minimum(u, v), w)
        j = q.argmax()
        assert q[j] > -0.02, (q[j], p)
        weights[i, tri[j]] = (u[j], v[j], w[j])
    return weights


def rim(mesh):
    xx, yy = np.array(json.load(open(P / "Source/rim.json")))
    return sample(mesh, list(zip(xx + 0.5, yy)))


def proj(cam, graph):
    p = cam.calc_matrix_camera(graph, x=1920, y=1080) @ cam.matrix_world.inverted()

    def screen(m, v):
        q = p @ (m @ Vector(v)).to_4d()
        return np.array([(1 + q.x / q.w) * 960, (1 - q.y / q.w) * 540])

    return screen
