import time

import psutil

process = psutil.Process()

def memory() -> float:
    return process.memory_info().rss / 1024**2

# class PerformanceEval:
#     def __init__(self):
#
#
#     def quick_mt_commit():
#         return time.perf_counter(), memory()