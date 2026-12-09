from collections import deque



class RoundRobin:
    # process layout: [id, arrival, remaining_burst, done_flag, burst,
    #                  completion, turnaround, waiting]

    def processdata(self, no_of_processes):
        process_data = []
        for i in range(no_of_processes):
            process_id = i + 1
            arrival_time = int(input(f"Enter Arrival Time for Process {process_id}: "))
            burst_time = int(input(f"Enter Burst Time for Process {process_id}: "))
            process_data.append([process_id, arrival_time, burst_time, 0, burst_time])

        quantam_time = int(input("Enter Time Slice: "))
        if quantam_time <= 0:
            raise ValueError("Time slice must be a positive integer")

        self.schedulingProcess(process_data, quantam_time)

    def schedulingProcess(self, process_data, quantam_time):
        start_time = []
        exit_time = []
        executed_process = []
        process_data.sort(key=lambda x: x[1])

        ready_queue = deque()
        s_time = 0
        next_arrival = 0  # index of the next process in process_data that has not arrived yet
        n = len(process_data)

        def admit_arrivals(upto):
            nonlocal next_arrival
            while next_arrival < n and process_data[next_arrival][1] <= upto:
                ready_queue.append(process_data[next_arrival])
                next_arrival += 1

        while True:
            admit_arrivals(s_time)
            if not ready_queue:
                if next_arrival >= n:
                    break
                s_time = process_data[next_arrival][1]  # CPU idle until next arrival
                continue

            p = ready_queue.popleft()
            run = min(quantam_time, p[2])
            start_time.append(s_time)
            s_time += run
            exit_time.append(s_time)
            executed_process.append(p[0])
            p[2] -= run

            # processes arriving during this slice enter the queue before the preempted one
            admit_arrivals(s_time)
            if p[2] > 0:
                ready_queue.append(p)
            else:
                p[3] = 1
                p.append(s_time)

        t_time = self.calculateTurnaroundTime(process_data)
        w_time = self.calculateWaitingTime(process_data)
        self.printData(process_data, t_time, w_time, executed_process, start_time, exit_time)

    def calculateTurnaroundTime(self, process_data):
        total_turnaround_time = 0
        for p in process_data:
            turnaround_time = p[5] - p[1]  # completion - arrival
            total_turnaround_time = total_turnaround_time + turnaround_time
            p.append(turnaround_time)
        return total_turnaround_time / len(process_data)

    def calculateWaitingTime(self, process_data):
        total_waiting_time = 0
        for p in process_data:
            waiting_time = p[6] - p[4]  # turnaround - burst
            total_waiting_time = total_waiting_time + waiting_time
            p.append(waiting_time)
        return total_waiting_time / len(process_data)

    def printData(self, process_data, average_turnaround_time, average_waiting_time, executed_process,
                  start_time, exit_time):
        process_data.sort(key=lambda x: x[0])
        print("Process_ID  Arrival  Burst  Completion  Turnaround  Waiting")
        for p in process_data:
            print(f"P{p[0]}\t\t{p[1]}\t{p[4]}\t{p[5]}\t\t{p[6]}\t\t{p[7]}")

        print(f'Average Turnaround Time: {average_turnaround_time}')
        print(f'Average Waiting Time: {average_waiting_time}')
        print(f'Sequence of Processes: {" -> ".join("P" + str(x) for x in executed_process)}')
        self.drawGantt(executed_process, start_time, exit_time)

    def drawGantt(self, sequence_of_process, start_time, exit_time):
        # merge consecutive slices of the same process into one block
        segments = []
        for pid, s, e in zip(sequence_of_process, start_time, exit_time):
            if segments and segments[-1][0] == pid and segments[-1][2] == s:
                segments[-1][2] = e
            else:
                segments.append([pid, s, e])
        blocks = []
        t = 0
        for pid, s, e in segments:
            if s > t:
                blocks.append(("IDLE", t, s))
            blocks.append((f"P{pid}", s, e))
            t = e
        top = "|"
        bottom = str(blocks[0][1])
        for label, s, e in blocks:
            top += f" {label} |"
            bottom = bottom.ljust(len(top) - 1) + str(e)
        print("\nGantt Chart:")
        print(top)
        print(bottom)


if __name__ == "__main__":
    n = int(input("Enter number of processes: "))
    rr = RoundRobin()
    rr.processdata(n)
