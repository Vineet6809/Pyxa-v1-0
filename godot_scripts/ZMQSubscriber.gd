extends Node

# ZMQ Subscriber (Restored)
# Requires Godot-ZMQ GDExtension
# Source: https://github.com/funatsufumiya/godot_zeromq

var ctx
var subscriber
var is_connected = false

# References
@onready var animation_player = $"../AnimationPlayer"
# @onready var face_material: StandardMaterial3D = $"../Sketchfab_model/root/GLTF_Scene/GLTF_Node/Object_2".get_surface_override_material(0)
@onready var floating_controller = $".."  # Root Node3D
@onready var avatar = $"../Sketchfab_model"

func _ready():
	print("[ZMQ] Initializing Subscriber...")
	
	# Try to check if ZMQ class exists
	if not ClassDB.class_exists("ZMQContext"):
		printerr("[ZMQ] CRITICAL: ZMQContext class not found! please install godot_zeromq GDExtension.")
		return

	ctx = ZMQContext.new()
	subscriber = ctx.create_socket(ZMQContext.SUB)
	
	# Connect to PyXA Brain
	var err = subscriber.connect_to_address("tcp://127.0.0.1:5556")
	if err == OK:
		print("[ZMQ] Connected to tcp://127.0.0.1:5556")
		subscriber.set_subscribe("") # Subscribe to all
		is_connected = true
	else:
		printerr("[ZMQ] Failed to connect: ", err)

func _process(delta):
	if not is_connected:
		return
		
	# Poll for messages
	# Note: API might differ based on extension version.
	# Assuming standard ZMQ API presented in godot_zeromq
	while subscriber.get_available_bytes() > 0:
		var msg_str = subscriber.recv_string()
		if msg_str:
			_handle_message(msg_str)

func _handle_message(msg_json: String):
	# Parse JSON
	var json = JSON.new()
	var error = json.parse(msg_json)
	if error == OK:
		var data = json.get_data()
		if typeof(data) == TYPE_DICTIONARY:
			if data.has("command"):
				_handle_command(data["command"])
	else:
		print("JSON Parse Error: ", json.get_error_message())

func _handle_command(cmd: String):
	print("CMD: ", cmd)
	match cmd:
		"show_avatar":
			if avatar: avatar.visible = true
		"hide_avatar":
			if avatar: avatar.visible = false
			
		"dock_avatar":
			if floating_controller:
				# Center (0,0) relative to parent (Window)
				if floating_controller.has_method("move_to"):
					floating_controller.move_to(Vector3(0.0, -0.5, 0.0))
			if avatar:
				avatar.scale = Vector3(0.75, 0.75, 0.75)
			print("Avatar Docked (ZMQ)")
				
		"float_avatar":
			if floating_controller:
				if floating_controller.has_method("move_to"):
					floating_controller.move_to(Vector3(0.0, 0.0, 0.0))
			if avatar:
				avatar.scale = Vector3(0.9, 0.9, 0.9)
			print("Avatar Floating (ZMQ)")
