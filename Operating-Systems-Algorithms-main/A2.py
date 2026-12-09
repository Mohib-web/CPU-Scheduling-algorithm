from Priority import Priority
from SJF import SJF
from RR import RoundRobin
from HRRN import HRRN

while True:
    process = []
    try:
        choice_algo = int(input("Press 1 for FCFS Algorithm \nPress 2 for SJF Algorithm \nPress 3 for Priority Algorithm "
                                "\nPress 4 for Round Robin Algorithm \nPress 5 for HRRN Algorithm\n: "))
    except ValueError:
        print("you entered an invalid input")
        continue

    if choice_algo == 1:
        n = int(input("how many process are there ? "))
        for i in range(n):
            AT = int(input(f"enter Arrival time for {i + 1} : "))
            BT = int(input(f"enter Burst time for {i + 1} : "))
            process.append([i + 1, AT, BT])

        # sort whole processes by arrival time (stable, so ties keep input order)
        process.sort(key=lambda x: x[1])

        START = []
        END = []
        time = 0
        for pid, AT, BT in process:
            time = max(time, AT)  # CPU stays idle until the process arrives
            START.append(time)
            time += BT
            END.append(time)

        total_tat = 0
        total_wt = 0
        print("Process_ID  Arrival  Burst  Completion  Turnaround  Waiting")
        for i, (pid, AT, BT) in enumerate(process):
            tat = END[i] - AT
            wt = tat - BT
            total_tat += tat
            total_wt += wt
            print(f"P{pid}\t\t{AT}\t{BT}\t{END[i]}\t\t{tat}\t\t{wt}")
        print(f"Average Turnaround Time: {total_tat / n}")
        print(f"Average Waiting Time: {total_wt / n}")

        print(f'Sequence of Process: {" -> ".join("P" + str(p[0]) for p in process)}')
        SJF().drawGantt([p[0] for p in process], START, END)

    elif choice_algo == 2:
        n = int(input("how many process are there ? "))
        sjf = SJF()
        sjf.processData(n)
    elif choice_algo == 3:
        n = int(input("how many process are there ? "))
        priority = Priority()
        priority.processData(n)
    elif choice_algo == 4:
        n = int(input("how many process are there ? "))
        RR = RoundRobin()
        RR.processdata(n)
    elif choice_algo == 5:
        n = int(input("how many process are there ? "))
        hrrn = HRRN()
        hrrn.processData(n)
    else:
        print("you entered an invalid input")

    choice = input("do you want to run any other algorithms : ? Y/N ")
    if choice == 'N' or choice == 'n':
        break
