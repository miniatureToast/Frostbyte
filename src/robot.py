import genesis as gs
import numpy as np
import trimesh
from . import config


def build_robot(scene):
    mesh = trimesh.load(config.PLOW_FILE, force="mesh")
    mesh.apply_scale(config.PLOW_SCALE)

    rot_matrix = trimesh.transformations.euler_matrix(
        np.radians(config.PLOW_EULER[0]),
        np.radians(config.PLOW_EULER[1]),
        np.radians(config.PLOW_EULER[2]),
        axes="sxyz",
    )
    mesh.apply_transform(rot_matrix)

    dims = mesh.extents
    min_z = float(mesh.bounds[0][2])

    # estimate robot density
    volume = abs(float(mesh.volume)) if (mesh.is_watertight and abs(mesh.volume) > 1e-6) else float(mesh.convex_hull.volume)
    effective_rho = config.ROBOT_MASS / max(volume, 1e-6)

    print("\n--- STL ROBOT GEOMETRY VERIFIED ---")
    print(f"File: {config.PLOW_FILE} (scale={config.PLOW_SCALE})")
    print(f"Scaled Dimensions [X, Y, Z]: {dims[0]:.3f}m, {dims[1]:.3f}m, {dims[2]:.3f}m")
    print(f"Lowest Z-Vertex offset: {min_z:.4f}m | Est. density: {effective_rho:.1f} kg/m^3")
    if max(dims) > 2.5 or max(dims) < 0.15:
        print("WARNING: Dimensions look out of meter scale! Check PLOW_SCALE (1.0=m, 0.0254=in, 0.001=mm).")
    print("-----------------------------------\n")

    # lowest point of stl
    spawn_pos = (
        config.PLOW_POS[0],
        config.PLOW_POS[1],
        -min_z + 0.002,
    )

    robot_morph = gs.morphs.Mesh(
        file=config.PLOW_FILE,
        pos=spawn_pos,
        euler=config.PLOW_EULER,
        scale=config.PLOW_SCALE,
        fixed=False,
        convexify=True,
        decompose_object_error_threshold=0.05,
        collision=True,
    )

    robot_entity = scene.add_entity(
        material=gs.materials.Rigid(
            rho=effective_rho,
            friction=config.ROBOT_FLOOR_FRICTION,     # Minimum rigid floor drag (0.01)
            coup_friction=config.PLOW_SNOW_FRICTION,  # Smooth snow sliding on blade
        ),
        morph=robot_morph,
        surface=gs.surfaces.Default(
            color=(0.5, 0.5, 0.55, 1.0)
        ),
    )
    return robot_entity