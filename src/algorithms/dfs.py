import time
import tracemalloc

from src.core.models import ScheduleState
from src.core.hard_constraints import is_valid_session


def dfs(session_options):
    """Find the first valid timetable using DFS with Backtracking.

    Each item in session_options represents one required session.
    Its inner list contains the possible complete Session objects for it.
    """
    start_time = time.perf_counter()
    visited_states = 0

    tracing_was_active = tracemalloc.is_tracing()
    if not tracing_was_active:
        tracemalloc.start()
    tracemalloc.reset_peak()
    memory_before, _ = tracemalloc.get_traced_memory()

    schedule = ScheduleState(sessions=[])

    def backtrack(index):
        nonlocal visited_states

        # All required sessions have been assigned.
        if index == len(session_options):
            return True

        # Try every possible option for the current required session.
        for candidate in session_options[index]:
            visited_states += 1

            if is_valid_session(candidate, schedule):
                schedule.sessions.append(candidate)

                if backtrack(index + 1):
                    return True

                # The next session could not be scheduled; undo this choice.
                schedule.sessions.pop()

        return False

    found = backtrack(0)

    execution_time = time.perf_counter() - start_time
    memory_after, memory_peak = tracemalloc.get_traced_memory()
    peak_memory_bytes = max(0, memory_peak - memory_before)

    if not tracing_was_active:
        tracemalloc.stop()

    result = schedule if found else None

    metrics = {
        "execution_time": execution_time,
        "visited_states": visited_states,
        "memory_peak_bytes": peak_memory_bytes,
    }

    return result, metrics
