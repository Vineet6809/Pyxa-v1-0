extends Node3D
class_name FloatingController

"""
FloatingController.gd
Stateless "Paimon-style" Levitating Kinematics.
ARCHITECT: Pure sine-wave physics with velocity-based visual feedback.
"""

# -- Configuration --
@export_group("Levitation Physics")
@export var hover_amplitude: float = 0.15  # Height variation in meters
@export var hover_frequency: float = 2.5   # Breaths per second
@export var vertical_bias: float = 1.4     # Base height from ground

@export_group("Inertial Tilt")
@export var tilt_sensitivity: float = 0.5  # Rotation Z per unit of velocity
@export var smoothing_speed: float = 8.0   # Lerp weight for visual recovery

# -- State --
var _total_time: float = 0.0
var _current_velocity: Vector3 = Vector3.ZERO
var _last_position: Vector3 = Vector3.ZERO

func _ready() -> void:
	_last_position = global_position
	# Initialize at bias
	position.y = vertical_bias

func _process(delta: float) -> void:
	_total_time += delta
	
	# 1. Apply Sine Wave Hover (The "Breathing" Effect)
	# Y = Bias + (Amplt * sin(freq * t))
	var wave_y = vertical_bias + (sin(_total_time * hover_frequency) * hover_amplitude)
	position.y = wave_y
	
	# 2. Calculate Instantaneous Velocity (for Tilt)
	# We derive this from actual movement to allow external control (PyXA) to drive root
	var current_pos = global_position
	# Ignore Y in velocity for tilt calculations (we only want horizontal drag)
	var horizontal_delta = (current_pos - _last_position) * Vector3(1, 0, 1)
	var instant_velocity = horizontal_delta / delta
	
	# Smooth out the velocity reading to prevent jitter
	_current_velocity = _current_velocity.lerp(instant_velocity, delta * smoothing_speed)
	
	# 3. Apply Tilt based on Horizontal Velocity
	# Moving Right (+) -> Tilt Left (+) (Standard banking)
	# Depending on model orientation, check signs. Assuming Z-forward, X-right.
	var target_tilt = -_current_velocity.x * tilt_sensitivity
	
	rotation.z = lerp(rotation.z, target_tilt, delta * smoothing_speed)
	
	# Update state
	_last_position = current_pos

# Public API for PyXA to force a "Jolted" state or similar
func impulse(strength: Vector3) -> void:
	_current_velocity += strength
