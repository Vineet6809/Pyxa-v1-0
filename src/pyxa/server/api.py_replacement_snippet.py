@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    if not app_state["agent"]:
        # Only start agent thread if not already injected (Headless mode)
        agent_thread = threading.Thread(target=run_agent_process, daemon=True)
        app_state["thread"] = agent_thread
        agent_thread.start()
        
        # Wait for agent to initialize
        await asyncio.sleep(2)
    else:
        print("[SERVER] Agent already initialized (GUI Mode).")

    # Start Knowledge Watcher
    librarian.start()
    
    # Start Avatar TCP Bridge
    from pyxa.ipc.tcp_server import bridge as avatar_bridge
    avatar_bridge.loop = asyncio.get_running_loop() 
    asyncio.create_task(avatar_bridge.start_server())
    await asyncio.sleep(0.5) 
    print("[SERVER] Avatar TCP Bridge started on port 5556")
    
    # Start Avatar Follower (Background Task)
    asyncio.create_task(avatar_follower_loop())
    
    yield
    
    # Shutdown
    print("[SERVER] Shutting down...")
    librarian.stop()
    
    if app_state["agent"]:
        app_state["agent"].request_stop()
    if app_state["qapp"]:
        app_state["qapp"].quit()

async def avatar_follower_loop():
    """
    Background task to keep the Avatar docked to the Dashboard.
    User Requirement: "Fixate the floating avatar to the dashboard... everywhere else hidden"
    """
    from pyxa.skills.windows_control import skill_find_window, skill_move_window
    from pyxa.ipc.tcp_server import bridge as avatar_server
    
    print("[FOLLOWER] Avatar Follower Loop Started")
    await asyncio.sleep(5) # Wait for startup
    
    while True:
        try:
            # Check Dashboard ("PyXA.*" or "Mission Control" or "Vite")
            dashboard = skill_find_window("PyXA.*") 
            if not dashboard.get("success"):
                dashboard = skill_find_window(".*Vite.*")
            
            # Check Avatar Window ("Godot Engine")
            avatar_win = skill_find_window("Godot.*") 
            
            if dashboard.get("success"):
                # Dashboard found
                d_rect = dashboard.get("rect") # [L, T, R, B]
                
                if avatar_win.get("success"):
                    # Move Avatar Next to Dashboard (Right Side)
                    width = 460
                    height = 690
                    
                    # Target: Right side of Dashboard with slight overlap/padding
                    target_x = d_rect[2] - width - 10
                    target_y = d_rect[3] - height - 10
                    
                    skill_move_window(avatar_win["window_title"], target_x, target_y, width, height)
                    
                    # Ensure Visible & Docked Mode
                    # Periodically refresh state
                    # We use fire-and-forget broadcast
                    json_msg_show = {"type": "command", "payload": {"command": "show_avatar"}}
                    json_msg_dock = {"type": "command", "payload": {"command": "dock_avatar"}}
                    
                    # Manual broadcast since we are outside request scope
                    # We imported 'avatar_server' which is the singleton 'bridge'
                    if avatar_server.loop:
                         avatar_server.broadcast(json_msg_show)
                         avatar_server.broadcast(json_msg_dock)
            else:
                 # Dashboard hidden/closed -> Hide Avatar
                 if avatar_win.get("success"):
                     json_msg_hide = {"type": "command", "payload": {"command": "hide_avatar"}}
                     if avatar_server.loop:
                        avatar_server.broadcast(json_msg_hide)
            
            await asyncio.sleep(0.5) 
            
        except Exception as e:
            # print(f"[FOLLOWER] Error: {e}")
            await asyncio.sleep(1.0)
