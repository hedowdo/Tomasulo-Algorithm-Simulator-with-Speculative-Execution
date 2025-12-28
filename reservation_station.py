class ReservationStation:

     def __init__(self, name):
        self.name = name
        self.op = None
        self.busy = False

        self.Vj = None
        self.Vk = None

        self.Qj = None
        self.Qk = None

        self.dest_rob = None

        self.remaining_cycles = 0
        self.executing = False

        self.offset = None
        self.address = None
