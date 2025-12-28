class ROBEntry:
    def __init__(self):

        self.busy = False
        self.op = None
        self.dest_reg = None
        self.value = None
        self.ready = False

        self.issue_cycle = None
        self.exec_start_cycle = None
        self.exec_end_cycle = None
        self.write_cycle = None
        self.commit_cycle = None