class Priority:
    # Process layout: [id, arrival, remaining_burst, priority, done_flag, burst,
    #                  completion, turnaround, waiting]

    def processData(self, proc):
        Process = []
        for i in range(proc):
            id = i + 1
            AT = int(input(f"Enter Arrival Time for Process {id}: "))
            BT = int(input(f"Enter Burst Time for Process {id}: "))
            priority = int(input(f"Enter Priority for Process {id}: "))
            Process.append([id, AT, BT, priority, 0, BT])
        self.schedulingProcess(Process)

    def schedulingProcess(self, Process):
        start_time = []
        exit_time = []
        s_time = 0
        sequence_of_process = []
        Process.sort(key=lambda x: x[1])
        while True:
            ready_queue = []
            normal_queue = []
            for p in Process:
                if p[1] <= s_time and p[4] == 0:
                    ready_queue.append([p[0], p[1], p[2], p[3], p[5]])
                elif p[4] == 0:
                    normal_queue.append([p[0], p[1], p[2], p[3], p[5]])
            if len(ready_queue) == 0 and len(normal_queue) == 0:
                break
            if len(ready_queue) != 0:
                # higher number = higher priority
                ready_queue.sort(key=lambda x: x[3], reverse=True)
                chosen = ready_queue[0][0]
            else:
                normal_queue.sort(key=lambda x: x[1])
                if s_time < normal_queue[0][1]:
                    s_time = normal_queue[0][1]
                chosen = normal_queue[0][0]

            start_time.append(s_time)
            s_time = s_time + 1
            e_time = s_time
            exit_time.append(e_time)
            sequence_of_process.append(chosen)
            for k in range(len(Process)):
                if Process[k][0] == chosen:
                    break
            Process[k][2] = Process[k][2] - 1
            if Process[k][2] == 0:
                Process[k][4] = 1
                Process[k].append(e_time)

        t_time = self.calculateTurnaroundTime(Process)
        w_time = self.calculateWaitingTime(Process)
        self.printData(Process, t_time, w_time, sequence_of_process, start_time, exit_time)

    def calculateTurnaroundTime(self, Process):
        total_turnaround_time = 0
        for p in Process:
            turnaround_time = p[6] - p[1]  # completion - arrival
            total_turnaround_time = total_turnaround_time + turnaround_time
            p.append(turnaround_time)
        return total_turnaround_time / len(Process)

    def calculateWaitingTime(self, Process):
        total_waiting_time = 0
        for p in Process:
            waiting_time = p[7] - p[5]  # turnaround - burst
            total_waiting_time = total_waiting_time + waiting_time
            p.append(waiting_time)
        return total_waiting_time / len(Process)

    def printData(self, Process, average_turnaround_time, average_waiting_time, sequence_of_process,
                  start_time, exit_time):
        Process.sort(key=lambda x: x[0])
        print("Process_ID  Arrival  Burst  Priority  Completion  Turnaround  Waiting")
        for p in Process:
            print(f"P{p[0]}\t\t{p[1]}\t{p[5]}\t{p[3]}\t  {p[6]}\t\t{p[7]}\t\t{p[8]}")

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
    n = int(input("Enter number of processes: "))
    priority = Priority()
    priority.processData(n)
