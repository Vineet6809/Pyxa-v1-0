extends Node
class_name ZMQSubscriber

"""
ZMQSubscriber.gd
ARCHITECT: One-way IPC Listener (PyXA -> Godot).
Requires: godot-zmq extension or compatible bindings.
Protocol: JSON over TCP.
"""

# Signals for other components to hook into
signal emotion_received(emotion_name: String, intensity: float)
signal speech_state_changed(is_speaking: bool)
signal pose_command_received(pose_name: String)

# -- Configuration --
@export var connection_str: String = "tcp://127.0.0.1:5555"
@export var topic_filter: String = "" # Empty = subscribe to everything
@export var poll_interval: float = 0.016 # ~60 FPS polling

# -- Dependencies --
# Assuming a ZMQContext global or class is available via extension
var _ctx
var _subscriber
var _json = JSON.new()
var _time_since_poll: float = 0.0

# -- Animation Refs (Hard reference for Architect strictness) --
# In a real scene, these should be exported NodePaths
# But per instructions, mapping 'speaking' -> Mouth Flap directly here or emitting signal
# We emit signal to decouple, but if immediate effect requested:
@export var animation_player: AnimationPlayer

func _ready() -> void:
	_initialize_zmq()

func _initialize_zmq() -> void:
	print("[ZMQ] Initializing Subscriber on: ", connection_str)
	try:
		# Pseudocode for standard Godot-ZMQ binding
		# Adjust based on specific extension API
		if ClassDB.class_exists("ZMQContext"):
			_ctx = ClassDB.instantiate("ZMQContext")
			_subscriber = _ctx.socket(2) # SUB
			_subscriber.connect(connection_str)
			_subscriber.subscribe(topic_filter)
			print("[ZMQ] Connected.")
		else:
			push_error("[ZMQ] ZMQContext class not found! Is the extension loaded?")
	except:
		push_error("[ZMQ] Failed to initialize.")

func _process(delta: float) -> void:
	if not _subscriber: return
	
	_time_since_poll += delta
	if _time_since_poll >= poll_interval:
		_time_since_poll = 0
		_poll_messages()

func _poll_messages() -> void:
	# Non-blocking poll loop
	# Assuming binding has recv_string or check for availability
	# while _subscriber.get_available() > 0:
	# Implementation depends on binding. Defensive generic approach:
	
	var msg = _subscriber.recv_string(1) # 1 = NOBLOCK
	while msg != "":
		_handle_payload(msg)
		msg = _subscriber.recv_string(1)

func _handle_payload(raw_string: String) -> void:
	# PyXA sends: { "emotion": "happy", "speaking": true }
	var err = _json.parse(raw_string)
	if err != OK:
		printerr("[ZMQ] Malformed JSON: ", raw_string)
		return
		
	var data = _json.data
	
	# 1. Speaking State (Mouth Flap)
	if "speaking" in data:
		var speaking = bool(data["speaking"])
		emit_signal("speech_state_changed", speaking)
		
		# Direct Animation Mapping (Simple Flap)
		if animation_player:
			if speaking:
				animation_player.play("mouth_flap_loop")
			else:
				animation_player.play("mouth_closed") # or stop()
	
	# 2. Emotion
	if "emotion" in data:
		var emo = str(data["emotion"])
		emit_signal("emotion_received", emo, 1.0)
		# Trigger expression blendshapes would happen in a separate ExpressionController
		print("[ZMQ] Emotion: ", emo)

	# 3. Shutdown
	if "command" in data and data["command"] == "shutdown":
		get_tree().quit()
