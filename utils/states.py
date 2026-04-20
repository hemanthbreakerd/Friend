# Central state management to prevent command conflicts
# Structure: { user_id: { "type": str, "step": str, "data": dict, "timer": asyncio.Task } }

states = {}

def set_state(user_id, state_type, step, data=None):
    states[user_id] = {
        "type": state_type,
        "step": step,
        "data": data or {}
    }

def get_state(user_id):
    return states.get(user_id)

def clear_state(user_id):
    state = states.pop(user_id, None)
    if state and state.get("timer"):
        state["timer"].cancel()
    return state
