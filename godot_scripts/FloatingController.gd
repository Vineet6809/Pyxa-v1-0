extends Node3D

# Paimon-Style Floating Controller
# No physics engine used. Pure procedural animation.

@export_group("Floating")
@export var hover_speed: float = 2.0
@export var hover_amplitude: float = 0.25
@export var reaction_speed: float = 5.0

@export_group("Kinematics")
@export var max_velocity: float = 5.0
@export var tilt_amount: float = 0.3 # Radians of tilt at max speed
@export var smooth_time: float = 0.1

var time_accumulator: float = 0.0
var target_position: Vector3 = Vector3.ZERO
var current_velocity: Vector3 = Vector3.ZERO
var initial_y: float = 0.0

func _ready():
	initial_y = position.y
	target_position = position

func _process(delta):
	time_accumulator += delta
	
	# 1. Vertical Hover (Sine Wave)
	# y = y0 + sin(t*speed) * amp
	var vertical_offset = sin(time_accumulator * hover_speed) * hover_amplitude
	
	# 2. Horizontal Movement (Lerp to Target)
	# Usually driven by IPC updates setting 'target_position'
	# Here we smoothly interpolate position
	var desired_pos = target_position
	# Override Y for procedural hover relative to current target height
	desired_pos.y = target_position.y + vertical_offset
	
	# Move
	var prev_pos = position
	position = position.lerp(desired_pos, delta * reaction_speed)
	
	# Calculate Velocity for Tilt
	# v = dx / dt
	var instant_velocity = (position - prev_pos) / delta
	current_velocity = current_velocity.lerp(instant_velocity, delta / smooth_time)
	
	# 3. Velocity Tilt
	# Tilt forward/back based on Z velocity
	# Tilt left/right based on X velocity
	# We rotate the mesh container, not the root, assumed to be child 0 or specific node
	# For simplicity, we rotate self but careful not to break movement axes if local
	
	var target_rot_x = clamp(current_velocity.z * tilt_amount, -0.5, 0.5)
	var target_rot_z = clamp(-current_velocity.x * tilt_amount, -0.5, 0.5)
	
	rotation.x = lerp_angle(rotation.x, target_rot_x, delta * 5.0)
	rotation.z = lerp_angle(rotation.z, target_rot_z, delta * 5.0)

# API for IPC Bridge
func move_to(pos: Vector3):
	target_position = pos

func set_speed(speed: float):
	hover_speed = speed
