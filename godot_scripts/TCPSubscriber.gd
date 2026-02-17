extends Node

# Native TCP Subscriber for PyXA
# Replaces ZMQ with StreamPeerTCP (No plugins required)

signal state_updated(new_state)
signal emotion_changed(emotion, intensity)
signal animation_triggered(anim_name, loop, speed)
signal audio_cue_received(cue_type)

const HOST = "127.0.0.1"
const PORT = 5556

var tcp: StreamPeerTCP
var status: int = 0
var connected: bool = false
var retry_timer: float = 0.0

func _ready():
	print("TCP: Initializing Native Subscriber...")
	tcp = StreamPeerTCP.new()
	_connect_tcp()

func _connect_tcp():
	print("TCP: Connecting to %s:%d..." % [HOST, PORT])
	var err = tcp.connect_to_host(HOST, PORT)
	if err != OK:
		print("TCP: Connection Error: ", err)

func _process(delta):
	tcp.poll()
	var new_status = tcp.get_status()
	
	if new_status != status:
		status = new_status
		match status:
			StreamPeerTCP.STATUS_NONE:
				print("TCP: Disconnected")
				connected = false
			StreamPeerTCP.STATUS_CONNECTING:
				print("TCP: Connecting...")
			StreamPeerTCP.STATUS_CONNECTED:
				print("TCP: Connected!")
				connected = true
			StreamPeerTCP.STATUS_ERROR:
				print("TCP: Connection Error")
				connected = false
				_disconnect_tcp()

	if connected:
		# Check for incoming data (Line Delimited JSON)
		var available = tcp.get_available_bytes()
		if available > 0:
			var data = tcp.get_utf8_string(available)
			_process_data_chunk(data)
	else:
		# Retry logic
		retry_timer += delta
		if retry_timer > 3.0:
			retry_timer = 0.0
			_connect_tcp()

func _disconnect_tcp():
	tcp.disconnect_from_host()

# Buffer to handle partial messages
var buffer: String = ""

func _process_data_chunk(chunk: String):
	buffer += chunk
	while "\n" in buffer:
		var split = buffer.split("\n", true, 1) # Split at first newline
		var line = split[0]
		buffer = split[1]
		if line.strip_edges() != "":
			_handle_json_message(line)

func _handle_json_message(json_str: String):
	var json = JSON.new()
	var error = json.parse(json_str)
	if error == OK:
		var packet = json.data
		if not "type" in packet: return
		
		var type = packet["type"]
		var payload = packet.get("payload", {})
		
		# print("TCP RX: ", type) 
		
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
		printerr("TCP: JSON Parse Error: ", json.get_error_message())

func _handle_command(payload: Dictionary):
	var cmd = payload.get("command", "")
	var floating_controller = get_tree().get_first_node_in_group("avatar_controller")
	var avatar = get_tree().get_first_node_in_group("avatar")

	match cmd:
		"dock_avatar":
			if floating_controller:
				# Move to right side
				floating_controller.move_to(Vector3(3.5, -0.8, 0.0)) 
				floating_controller.set_speed(0.5)
			if avatar:
				avatar.scale = Vector3(0.8, 0.8, 0.8)
			print("Avatar docked (TCP)")
			
		"float_avatar":
			if floating_controller:
				floating_controller.move_to(Vector3(0.0, 0.0, 0.0)) # Center
				floating_controller.set_speed(2.0)
			if avatar:
				avatar.scale = Vector3(1.0, 1.0, 1.0)
			print("Avatar floating (TCP)")

		"hide_avatar":
			if avatar: avatar.visible = false
			print("Avatar hidden")

		"show_avatar":
			if avatar: avatar.visible = true
			print("Avatar shown")

		_:
			print("Unknown command: %s" % cmd)
