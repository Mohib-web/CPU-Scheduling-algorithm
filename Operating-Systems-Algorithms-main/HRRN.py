class HRRN:
    # Highest Response Ratio Next (non-preemptive).
    # Response Ratio = (Waiting Time + Burst Time) / Burst Time
    # process layout: [id, arrival, burst, done_flag, completion, turnaround, waiting]

    def processData(self, no_of_processes):
        process_data = []
        for i in range(no_of_processes):
            AT = int(input(f"enter Arrival time for {i + 1} : "))
            BT = int(input(f"enter Burst time for {i + 1} : "))
            if BT <= 0:
                raise ValueError("Burst time must be a positive integer")
            process_data.append([i + 1, AT, BT, 0])
        self.schedulingProcess(process_data)

    def schedulingProcess(self, process_data):
        start_time = []
        exit_time = []
        sequence_of_process = []
        s_time = 0
        process_data.sort(key=lambda x: x[1])

        while True:
            pending = [p for p in process_data if p[3] == 0]
            if not pending:
                break

            ready_queue = [p for p in pending if p[1] <= s_time]
            if not ready_queue:
                # CPU idle until the next process arrives
                s_time = min(p[1] for p in pending)
                continue

            print(f"\nAt time {s_time}, Response Ratios:")
            for p in ready_queue:
                waiting = s_time - p[1]
                print(f"  P{p[0]}: ({waiting} + {p[2]}) / {p[2]} = {(waiting + p[2]) / p[2]:.2f}")

            # highest response ratio; ties go to the earlier arrival (list is sorted by arrival)
            chosen = max(ready_queue, key=lambda p: (s_time - p[1] + p[2]) / p[2])

            start_time.append(s_time)
            s_time = s_time + chosen[2]  # non-preemptive: runs to completion
            exit_time.append(s_time)
            sequence_of_process.append(chosen[0])
            chosen[3] = 1
            chosen.append(s_time)

        t_time = self.calculateTurnaroundTime(process_data)
        w_time = self.calculateWaitingTime(process_data)
        self.printData(process_data, t_time, w_time, sequence_of_process, start_time, exit_time)

    def calculateTurnaroundTime(self, process_data):
        total_turnaround_time = 0
        for p in process_data:
            turnaround_time = p[4] - p[1]  # completion - arrival
            total_turnaround_time = total_turnaround_time + turnaround_time
            p.append(turnaround_time)
        return total_turnaround_time / len(process_data)

    def calculateWaitingTime(self, process_data):
        total_waiting_time = 0
        for p in process_data:
            waiting_time = p[5] - p[2]  # turnaround - burst
            total_waiting_time = total_waiting_time + waiting_time
            p.append(waiting_time)
        return total_waiting_time / len(process_data)

    def printData(self, process_data, average_turnaround_time, average_waiting_time, sequence_of_process,
                  start_time, exit_time):
        process_data.sort(key=lambda x: x[0])
        print("\nProcess_ID  Arrival  Burst  Completion  Turnaround  Waiting")
        for p in process_data:
            print(f"P{p[0]}\t\t{p[1]}\t{p[2]}\t{p[4]}\t\t{p[5]}\t\t{p[6]}")

        print(f'Average Turnaround Time: {average_turnaround_time}')
        print(f'Average Waiting Time: {average_waiting_time}')
        print(f'Sequence of Process: {" -> ".join("P" + str(x) for x in sequence_of_process)}')
        self.drawGantt(sequence_of_process, start_time, exit_time)

    def drawGantt(self, sequence_of_process, start_time, exit_time):
        blocks = []
        t = 0
        for pid, s, e in zip(sequence_of_process, start_time, exit_time):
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
    no_of_processes = int(input("Enter number of processes: "))
    hrrn = HRRN()
    hrrn.processData(no_of_processes)
