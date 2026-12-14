import multiprocessing
import time

# Define separate functions for each condition
def check_condition_1(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 10:
        termination_event.set()
        result_queue.put((1, True, time_to_check))
    else:
        result_queue.put((1, False, time_to_check))

def check_condition_2(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 11:
        termination_event.set()
        result_queue.put((2, True, time_to_check))
    else:
        result_queue.put((2, False, time_to_check))

def check_condition_3(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 12:
        termination_event.set()
        result_queue.put((3, True, time_to_check))
    else:
        result_queue.put((3, False, time_to_check))

def check_condition_4(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 13:
        termination_event.set()
        result_queue.put((4, True, time_to_check))
    else:
        result_queue.put((4, False, time_to_check))

def check_condition_5(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 14:
        termination_event.set()
        result_queue.put((5, True, time_to_check))
    else:
        result_queue.put((5, False, time_to_check))

def check_condition_6(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 15:
        termination_event.set()
        result_queue.put((6, True, time_to_check))
    else:
        result_queue.put((6, False, time_to_check))

def check_condition_7(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 16:
        termination_event.set()
        result_queue.put((7, True, time_to_check))
    else:
        result_queue.put((7, False, time_to_check))

def check_condition_8(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 17:
        termination_event.set()
        result_queue.put((8, True, time_to_check))
    else:
        result_queue.put((8, False, time_to_check))

def check_condition_9(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 18:
        termination_event.set()
        result_queue.put((9, True, time_to_check))
    else:
        result_queue.put((9, False, time_to_check))

def check_condition_10(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 19:
        termination_event.set()
        result_queue.put((10, True, time_to_check))
    else:
        result_queue.put((10, False, time_to_check))

def check_condition_11(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 20:
        termination_event.set()
        result_queue.put((11, True, time_to_check))
    else:
        result_queue.put((11, False, time_to_check))

def check_condition_12(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 21:
        termination_event.set()
        result_queue.put((12, True, time_to_check))
    else:
        result_queue.put((12, False, time_to_check))

def check_condition_13(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 22:
        termination_event.set()
        result_queue.put((13, True, time_to_check))
    else:
        result_queue.put((13, False, time_to_check))

def check_condition_14(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 23:
        termination_event.set()
        result_queue.put((14, True, time_to_check))
    else:
        result_queue.put((14, False, time_to_check))

def check_condition_15(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 24:
        termination_event.set()
        result_queue.put((15, True, time_to_check))
    else:
        result_queue.put((15, False, time_to_check))

def check_condition_16(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 25:
        termination_event.set()
        result_queue.put((16, True, time_to_check))
    else:
        result_queue.put((16, False, time_to_check))

def check_condition_17(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 26:
        termination_event.set()
        result_queue.put((17, True, time_to_check))
    else:
        result_queue.put((17, False, time_to_check))

def check_condition_18(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 27:
        termination_event.set()
        result_queue.put((18, True, time_to_check))
    else:
        result_queue.put((18, False, time_to_check))

def check_condition_19(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 28:
        termination_event.set()
        result_queue.put((19, True, time_to_check))
    else:
        result_queue.put((19, False, time_to_check))

def check_condition_20(num, start_event, result_queue, termination_event):
    start_event.wait()  # Wait for the signal to start
    start_time = time.time()
    time_to_check = time.time() - start_time  # Time taken to reach the if statement
    if num == 29:
        termination_event.set()
        result_queue.put((20, True, time_to_check))
    else:
        result_queue.put((20, False, time_to_check))

def main():
    num = 10  # Example number to be tested (change this to test different conditions)
    start_event = multiprocessing.Event()
    result_queue = multiprocessing.Queue()
    termination_event = multiprocessing.Event()

    # Create processes for each condition
    processes = [
        multiprocessing.Process(target=check_condition_1, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_2, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_3, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_4, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_5, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_6, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_7, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_8, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_9, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_10, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_11, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_12, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_13, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_14, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_15, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_16, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_17, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_18, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_19, args=(num, start_event, result_queue, termination_event)),
        multiprocessing.Process(target=check_condition_20, args=(num, start_event, result_queue, termination_event)),
    ]

    # Start all processes
    for process in processes:
        process.start()

    # Signal all processes to start
    start_event.set()

    # Wait for termination event or all processes to finish
    for process in processes:
        process.join()

    # Collect the results
    results = []
    while not result_queue.empty():
        result = result_queue.get()
        results.append(result)

    # Print the results
    for condition_id, met_condition, time_to_check in results:
        status = "met" if met_condition else "did not meet"
        print(f"Condition {condition_id} {status} the criteria and took {time_to_check:.2f} seconds to reach the if statement.")

    # Ensure all processes are terminated
    for process in processes:
        if process.is_alive():
            process.terminate()

if __name__ == "__main__":
    main()
