class SJF:
    # Preemptive SJF (Shortest Remaining Time First).
    # process layout: [id, arrival, remaining_burst, done_flag, burst,
    #                  completion, turnaround, waiting]

    def processData(self, no_of_processes):
        process_data = []
        for i in range(no_of_processes):
            AT = int(input(f"enter Arrival time for {i + 1} : "))
            BT = int(input(f"enter Burst time for {i + 1} : "))
            process_data.append([i + 1, AT, BT, 0, BT])
        self.schedulingProcess(process_data)

    def schedulingProcess(self, process_data):
        start_time = []
        exit_time = []
        s_time = 0
        sequence_of_process = []
        process_data.sort(key=lambda x: x[1])

        while True:
            ready_queue = []
            normal_queue = []
            for p in process_data:
                if p[1] <= s_time and p[3] == 0:
                    ready_queue.append([p[0], p[1], p[2], p[4]])
                elif p[3] == 0:
                    normal_queue.append([p[0], p[1], p[2], p[4]])
            if len(ready_queue) == 0 and len(normal_queue) == 0:
                break
            if len(ready_queue) != 0:
                ready_queue.sort(key=lambda x: x[2])  # shortest remaining time first
                chosen = ready_queue[0][0]
            else:
                if s_time < normal_queue[0][1]:
                    s_time = normal_queue[0][1]
                chosen = normal_queue[0][0]

            start_time.append(s_time)
            s_time = s_time + 1
            e_time = s_time
            exit_time.append(e_time)
            sequence_of_process.append(chosen)
            for k in range(len(process_data)):
                if process_data[k][0] == chosen:
                    break
            process_data[k][2] = process_data[k][2] - 1
            if process_data[k][2] == 0:
                process_data[k][3] = 1
                process_data[k].append(e_time)

        t_time = self.calculateTurnaroundTime(process_data)
        w_time = self.calculateWaitingTime(process_data)
        self.printData(process_data, t_time, w_time, sequence_of_process, start_time, exit_time)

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

    def printData(self, process_data, average_turnaround_time, average_waiting_time, sequence_of_process,
                  start_time, exit_time):
        process_data.sort(key=lambda x: x[0])
        print("Process_ID  Arrival  Burst  Completion  Turnaround  Waiting")
        for p in process_data:
            print(f"P{p[0]}\t\t{p[1]}\t{p[4]}\t{p[5]}\t\t{p[6]}\t\t{p[7]}")

        print(f'Average Turnaround Time: {average_turnaround_time}')
        print(f'Average Waiting Time: {average_waiting_time}')
        print(f'Sequence of Process: {" -> ".join("P" + str(x) for x in sequence_of_process)}')
        self.drawGantt(sequence_of_process, start_time, exit_time)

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
    no_of_processes = int(input("Enter number of processes: "))
    sjf = SJF()
    sjf.processData(no_of_processes)
