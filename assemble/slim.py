"""Makes shapes lighter with Blender's own thinning, without opening a window. Other scripts call slim(); this file also runs inside Blender."""
import os, pathlib, subprocess, sys, tempfile
import numpy as np

BLENDER = pathlib.Path('C:/Program Files/Blender Foundation')


def slim(shapes, want, jobs=2):
    """shapes = [(points, triangles)], want = how many triangles each may keep. Gives the same list back, lighter."""
    exe = sorted(BLENDER.glob('*/blender.exe'))[-1]
    with tempfile.TemporaryDirectory() as t:
        order = np.argsort([-len(f) for _, f in shapes])
        run = []
        for j in range(jobs):
            mine = order[j::jobs]
            np.savez(f'{t}/in{j}.npz', ids=mine, want=[want[i] for i in mine], **{f'p{i}': shapes[i][0].astype('f4') for i in mine}, **{f'f{i}': shapes[i][1].astype('i4') for i in mine})
            run.append(subprocess.Popen([str(exe), '-b', '--factory-startup', '-P', __file__, '--', f'{t}/in{j}.npz', f'{t}/out{j}.npz'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)))
        out = [None] * len(shapes)
        for j, r in enumerate(run):
            log = r.communicate()[0]
            if not os.path.exists(f'{t}/out{j}.npz'):
                raise SystemExit(log[-3000:])
            with np.load(f'{t}/out{j}.npz') as z:
                for i in order[j::jobs]:
                    out[i] = (z[f'p{i}'].astype(float), z[f'f{i}'].astype(int))
    return out


def inside_blender(src, dst):
    import bpy
    z, out = np.load(src), {}
    for i, want in zip(z['ids'], z['want']):
        P, F = z[f'p{i}'], z[f'f{i}']
        key = np.round(P / max(1e-9, np.ptp(P, axis=0).max()) * 2e5).astype(np.int64)      # points that lie on top of each other become one
        _, first, ix = np.unique(key, axis=0, return_index=True, return_inverse=True)
        P, F = P[first], ix.ravel()[F]
        F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
        if len(F) > want:
            m = bpy.data.meshes.new('m')
            m.vertices.add(len(P))
            m.vertices.foreach_set('co', P.ravel())
            m.loops.add(len(F) * 3)
            m.loops.foreach_set('vertex_index', F.ravel().astype('i4'))
            m.polygons.add(len(F))
            m.polygons.foreach_set('loop_start', np.arange(0, len(F) * 3, 3, dtype='i4'))
            m.update(calc_edges=True)
            m.validate()
            o = bpy.data.objects.new('o', m)
            bpy.context.scene.collection.objects.link(o)
            d = o.modifiers.new('d', 'DECIMATE')
            d.ratio = float(want) / len(F)
            d.use_collapse_triangulate = True
            e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            P = np.empty(len(e.vertices) * 3, 'f4')
            e.vertices.foreach_get('co', P)
            P = P.reshape(-1, 3)
            e.calc_loop_triangles()
            F = np.empty(len(e.loop_triangles) * 3, 'i4')
            e.loop_triangles.foreach_get('vertices', F)
            F = F.reshape(-1, 3)
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(m)
        out[f'p{i}'], out[f'f{i}'] = P, F
    np.savez(dst, **out)


if __name__ == '__main__' and '--' in sys.argv:
    inside_blender(*sys.argv[sys.argv.index('--') + 1:])
