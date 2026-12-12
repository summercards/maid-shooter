extends Node3D
var clips := [&"Idle_Left",&"Fire_Left",&"Turn_Left_Back",&"Idle_Back",&"Fire_Back",&"Turn_Back_Right",&"Settle_Right",&"Idle_Right",&"Fire_Right",&"Turn_Right_Back",&"Turn_Back_Left",&"Settle_Left"]
var current := 0
var elapsed := 0.0
@onready var playback: AnimationNodeStateMachinePlayback = $MaidPlayer/AnimationTree.get("parameters/playback")
func _ready() -> void:
 playback.start(clips[current])
func _process(delta: float) -> void:
 elapsed += delta
 var limit := 3.0 if str(clips[current]).begins_with("Idle") else 2.3 if str(clips[current]).begins_with("Turn") else 1.5
 if elapsed < limit:return
 elapsed = 0.0
 current = (current + 1) % clips.size()
 playback.start(clips[current],true)
