import os

# Output directory
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Export directory
EXPORT_DIR = os.path.join(OUTPUT_DIR, "frames")
os.makedirs(EXPORT_DIR, exist_ok=True)

# --- SCENE ---
# Steps
DT = 2e-3           # Step interval (sec)
SUBSTEPS = 40       # Num of calcs per step
STEPS_COUNT = 1500  # Total steps
FRAME_INTERVAL = 5  # N steps per frame

# --- SNOW  ---
SNOW_SIZE = (2.0, 1.0, 0.15) # width should be 2x-3x of plow width
SNOW_POS = (1.4, 0.0, SNOW_SIZE[2] * 0.55)

# environ
# MPM_LOWER_BOUND = (SNOW_POS[0] - (SNOW_SIZE[0] * 0.5 + 0.5), SNOW_POS[1] - (SNOW_SIZE[1] * 0.5 + 0.5), -0.1) 
# MPM_UPPER_BOUND = (SNOW_POS[0] + (SNOW_SIZE[0] * 0.5 + 0.5), SNOW_POS[1] + (SNOW_SIZE[1] * 0.5 + 0.5), 0.8)
MPM_LOWER_BOUND = (0.0, -1.0, -0.1) 
MPM_UPPER_BOUND = (4.0, 1.0, 0.8)
GRAVITY = (0.0, 0.0, -9.81)    
GRID_DENSITY = 45 #60

TERRAIN_FRICTION = 1.2

# STIFFNESS (lower is softer)
# 1e3 (powder) to 3e4 (compact) to 5e5 (icy)
SNOW_YOUNG_MODULUS = 5e3    

# PACKING ability (lower is looser)
# 0.1 (powder) to 0.2 (compact) to 0.35 (icy)
SNOW_POISSON_RATIO = 0.15

# DENSITY in kg/m^3 (lower is fluffier)
# 50.0 (powder) to 200.0 (compact) to 400.0 (icy)
SNOW_DENSITY = 100.0

# --- ROBOT --- 
PLOW_FILE = "assets/v3_final.stl"
#PLOW_FILE = "assets/plow_final.urdf"
PLOW_POS = (-0.9, 0.0, 0.0)
PLOW_EULER = (0.0, 0.0, 0.0)  # orientation correction
PLOW_SCALE = 1.0 # size scale from (units) to m

ROBOT_MASS = 25.0         # 21.81 without battery n stuff
ROBOT_FLOOR_FRICTION = 0.01
PLOW_SNOW_FRICTION = 0.03 

WHEEL_RADIUS = 0.10     
NUM_MOTORS = 4          
STALL_TORQUE = 17.41    # 17.41 per motor
NO_LOAD_OMEGA = 37.70  # 37.70  
TIRE_MU = 0.60         # cold concrete

LATERAL_GRIP_DAMPING = 250.0      # N / (m/s)
YAW_GRIP_DAMPING = 80.0           # N*m / (rad/s)