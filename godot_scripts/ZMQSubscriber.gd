extends Node

# ZMQ Subscriber for PyXA
# Requires using a ZMQ GDExtension/Module for Godot.
# If unavailable, you must switch PyXA to use raw TCP sockets.

signal state_updated(new_state)
signal emotion_changed(emotion, intensity)
signal animation_triggered(anim_name, loop, speed)
signal audio_cue_received(cue_type)

const PORT = 5555
const TOPIC = "" # Subscribe to all

var ctx
var socket
var poller
var is_connected = false

func _ready():
	print("ZMQ: Initializing Subscriber...")
	_connect_zmq()

func _connect_zmq():
	# Attempt to load ZMQ classes. 
	# Note: Class names depend on the specific addon (e.g., GodotZMQ vs godot-zmq)
	# This implementation assumes a standard 'ZMQContext' global class.
	
	if not ClassDB.class_exists("ZMQContext"):
		printerr("ZMQ Addon not found! Please install a ZMQ GDExtension or switch PyXA to raw TCP.")
		return

	ctx = ClassDB.instantiate("ZMQContext")
	socket = ctx.create_socket(ctx.SUB)
	
	# Connect to PyXA (Publisher)
	var err = socket.connect("tcp://127.0.0.1:%d" % PORT)
	if err == OK:
		socket.set_subscribe(TOPIC)
		is_connected = true
		print("ZMQ: Connected to localhost:%d" % PORT)
	else:
		printerr("ZMQ: Connection failed: %d" % err)

func _process(_delta):
	if not is_connected: return
	
	# Poll for messages
	# Depending on binding, might be socket.get_string() or socket.recv_string()
	# We loop to drain the queue
	while true:
		var msg = socket.recv_string(1) # 1 = ZMQ_DONTWAIT (Non-blocking)
		if msg == null or msg == "":
			break # Empty queue
			
		_handle_message(msg)

func _handle_message(json_str: String):
	var json = JSON.new()
	var error = json.parse(json_str)
	if error == OK:
		var data = json.data
		if not "type" in data: return
		
		var type = data["type"]
		var payload = data.get("payload", {})
		
		print("ZMQ Received: %s" % type)
		
		match type:
			"state_update":
				emit_signal("state_updated", payload.get("state", "idle"))
			"emotion":
				emit_signal("emotion_changed", payload.get("emotion", "neutral"), payload.get("intensity", 1.0))
			"animation":
				emit_signal("animation_triggered", payload.get("animation"), payload.get("loop", false), payload.get("speed", 1.0))
			"audio_cue":
				emit_signal("audio_cue_received", payload.get("cue"))
			"command":
				_handle_command(payload)
	else:
		printerr("ZMQ: JSON Parse Error")

func _handle_command(payload: Dictionary):
	var cmd = payload.get("command", "")
	var floating_controller = get_tree().get_first_node_in_group("avatar_controller")
	var avatar = get_tree().get_first_node_in_group("avatar")

	match cmd:
		"dock_avatar":
			if floating_controller:
				# Move to the right side, clear of the dashboard text
				# Assuming camera is at z=5 looking at 0,0
				floating_controller.move_to(Vector3(3.5, -0.8, 0.0)) 
				floating_controller.set_speed(0.5)
			# Optional: Scale down
			if avatar:
				avatar.scale = Vector3(0.8, 0.8, 0.8)
			print("Avatar docked")
			
		"float_avatar":
			if floating_controller:
				floating_controller.move_to(Vector3(0.0, 0.0, 0.0)) # Center
				floating_controller.set_speed(2.0)
			if avatar:
				avatar.scale = Vector3(1.0, 1.0, 1.0)
			print("Avatar floating")

		"hide_avatar":
			if avatar: avatar.visible = false
			print("Avatar hidden")

		"show_avatar":
			if avatar: avatar.visible = true
			print("Avatar shown")

		_:
			print("Unknown command: %s" % cmd)

func _exit_tree():
	if socket:
		socket.close()
	if ctx:
		ctx.term()
