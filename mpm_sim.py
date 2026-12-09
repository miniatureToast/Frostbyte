import src
import genesis as gs
from src import config, terrain, robot
import numpy as np
import csv
import time
import os
import open3d as o3d
import glob
from tqdm import tqdm

def quat_to_yaw(q):
    """Extract world yaw (radians) from Genesis [w, x, y, z] quaternion."""
    w, x, y, z = q
    return float(np.arctan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z)))

print("Clearing previous frames...")
old_frames = glob.glob(os.path.join(config.EXPORT_DIR, "*"))
for f in old_frames:
    os.remove(f)

scene = gs.Scene(
    sim_options=gs.options.SimOptions(
        dt=config.DT,
        substeps=config.SUBSTEPS,
        gravity=config.GRAVITY,
    ),
    rigid_options=gs.options.RigidOptions(
        friction_cone=gs.friction_cone.elliptic,
        enable_torsional_friction=True,
    ),
    mpm_options=gs.options.MPMOptions(
        lower_bound=config.MPM_LOWER_BOUND,
        upper_bound=config.MPM_UPPER_BOUND,
        grid_density=config.GRID_DENSITY,
    ),
    show_viewer=False,
)

snow_bed = terrain.build_environment(scene)
robot_entity = robot.build_robot(scene)
scene.build()

# Enforce exact target mass from Onshape regardless of STL watertightness
if hasattr(robot_entity.links[0], "set_mass"):
    robot_entity.links[0].set_mass(config.ROBOT_MASS)

actual_mass = float(robot_entity.get_mass())
max_traction_force = config.TIRE_MU * actual_mass * abs(config.GRAVITY[2])
max_yaw_torque = max_traction_force * 0.30  # Approximate tire track moment arm
print(f"Physics Mass: {actual_mass:.2f} kg | Max Tire Traction: {max_traction_force:.1f} N")

robot_entity.set_dofs_velocity(np.zeros(6, dtype=np.float32))
initial_yaw = quat_to_yaw(robot_entity.get_quat().cpu().numpy())

print("Starting Headless Force-Based Plowing with Frame Baking...")
start_time = time.time()
frame_idx = 0

# baked frames export directory
telemetry_path = os.path.join(config.OUTPUT_DIR, "plow_telemetry.csv")
positions_path = os.path.join(config.OUTPUT_DIR, "plow_positions.csv")

with open(telemetry_path, mode="w", newline="") as telemetry_file, \
     open(positions_path, mode="w", newline="") as pos_file:

    telemetry_writer = csv.writer(telemetry_file)
    telemetry_writer.writerow([
        "Step", "Time (s)",
        "Vel_Fwd (m/s)", "Drive_Force (N)", "Traction_Limited",
        "Force_X (N)", "Force_Y (N)", "Force_Z (N)",
        "Torque_Roll (Nm)", "Torque_Pitch (Nm)", "Torque_Yaw (Nm)"
    ])

    pos_writer = csv.writer(pos_file)
    pos_writer.writerow(["Frame", "X", "Y", "Z", "qw", "qx", "qy", "qz"])

    for step in tqdm(range(config.STEPS_COUNT), desc="Baking Frames", unit="step"):
        vel = robot_entity.get_dofs_velocity().cpu().numpy()
        curr_yaw = quat_to_yaw(robot_entity.get_quat().cpu().numpy())
        delta_yaw = np.arctan2(np.sin(curr_yaw - initial_yaw), np.cos(curr_yaw - initial_yaw))

        fwd = np.array([np.cos(delta_yaw), np.sin(delta_yaw)])
        lat = np.array([-np.sin(delta_yaw), np.cos(delta_yaw)])

        v_fwd = float(np.dot(vel[0:2], fwd))
        v_lat = float(np.dot(vel[0:2], lat))
        w_yaw = float(vel[5])
        
        if step > 50:
            # 1. DC motor torque-speed curve across all motors
            wheel_omega = max(0.0, v_fwd) / config.WHEEL_RADIUS
            motor_torque = np.clip(
                config.STALL_TORQUE * (1.0 - wheel_omega / config.NO_LOAD_OMEGA),
                0.0,
                config.STALL_TORQUE,
            )
            motor_force = (config.NUM_MOTORS * motor_torque) / config.WHEEL_RADIUS

            # 2. Longitudinal drive force capped by tire traction (simulates wheelspin)
            traction_limited = int(motor_force > max_traction_force)
            f_drive = min(motor_force, max_traction_force)

            # 3. Virtual lateral tire grip + friction-circle limit
            f_lat = np.clip(-config.LATERAL_GRIP_DAMPING * v_lat, -max_traction_force, max_traction_force)
            planar_mag = np.hypot(f_drive, f_lat)
            if planar_mag > max_traction_force:
                scale = max_traction_force / planar_mag
                f_drive *= scale
                f_lat *= scale

            # 4. Virtual yaw tire scrub damping
            tau_yaw = np.clip(-config.YAW_GRIP_DAMPING * w_yaw, -max_yaw_torque, max_yaw_torque)

            f_xy = f_drive * fwd + f_lat * lat
            robot_entity.control_dofs_force(
                np.array([f_xy[0], f_xy[1], 0.0, 0.0, 0.0, tau_yaw], dtype=np.float32)
            )
        else:
            # Let robot and MPM snow settle gently onto the ground plane
            f_drive = 0.0
            traction_limited = 0
            robot_entity.control_dofs_force(np.zeros(6, dtype=np.float32))

        scene.step()
        
        # export frames
        if step % config.FRAME_INTERVAL == 0:
            # save snow particles
            snow_path = os.path.join(config.EXPORT_DIR, f"snow_{frame_idx:04d}.ply")
            points = snow_bed.get_particles_pos().cpu().numpy()
            pcd = o3d.geometry.PointCloud()
            pcd.points = o3d.utility.Vector3dVector(points)
            o3d.io.write_point_cloud(snow_path, pcd)
            
            # save plow pos
            p = robot_entity.get_pos().cpu().numpy()
            q = robot_entity.get_quat().cpu().numpy()  # Genesis uses [w, x, y, z]
            pos_writer.writerow([frame_idx, p[0], p[1], p[2], q[0], q[1], q[2], q[3]])
            
            frame_idx += 1
        
        # log telemetry (unused rn)
        if step % 10 == 0:
            forces = -robot_entity.get_dofs_force().cpu().numpy()
            sim_time = step * config.DT
            telemetry_writer.writerow([
                step, f"{sim_time:.3f}",
                f"{forces[0]:.2f}", f"{forces[1]:.2f}", f"{forces[2]:.2f}",
                f"{forces[3]:.2f}", f"{forces[4]:.2f}", f"{forces[5]:.2f}"
            ])

print(f"\nSimulation Baked in {time.time() - start_time:.1f} seconds.")