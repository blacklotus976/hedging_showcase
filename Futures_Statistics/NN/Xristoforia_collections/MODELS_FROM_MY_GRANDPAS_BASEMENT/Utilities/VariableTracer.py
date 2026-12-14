class TracerInt(int):
    """An int that remembers if it originated from hidden/ff and with what multiplier."""
    def __new__(cls, value, kind, multiplier=1):
        obj = super().__new__(cls, value)
        obj.kind = kind
        obj.multiplier = multiplier
        return obj

    def __reduce__(self):
        # Let pickle/deepcopy fall back to a plain int.
        return (int, (int(self),))

    # ----- arithmetic that returns new TracerInt -----
    def __add__(self, other):
        if isinstance(other, TracerInt):
            if self.kind != other.kind:
                raise ValueError("Cannot mix hidden and ff tracers in addition")
            return TracerInt(int(self) + int(other), self.kind, self.multiplier + other.multiplier)
        return TracerInt(int(self) + other, self.kind, self.multiplier)

    def __radd__(self, other): return self.__add__(other)
    def __sub__(self, other):
        if isinstance(other, TracerInt):
            if self.kind != other.kind:
                raise ValueError("Cannot mix hidden and ff tracers in subtraction")
            return TracerInt(int(self) - int(other), self.kind, self.multiplier - other.multiplier)
        return TracerInt(int(self) - other, self.kind, self.multiplier)
    def __rsub__(self, other):
        return TracerInt(other - int(self), self.kind, self.multiplier)  # not tracked

    def __mul__(self, other):
        if isinstance(other, TracerInt):
            if self.kind != other.kind:
                raise ValueError("Cannot mix hidden and ff tracers in multiplication")
            return TracerInt(int(self) * int(other), self.kind, self.multiplier * other.multiplier)
        return TracerInt(int(self) * other, self.kind, self.multiplier * other)

    def __rmul__(self, other): return self.__mul__(other)

    def __floordiv__(self, other):
        if isinstance(other, TracerInt):
            if self.kind != other.kind:
                raise ValueError("Cannot mix hidden and ff tracers in division")
            return TracerInt(int(self) // int(other), self.kind, self.multiplier // other.multiplier)
        return TracerInt(int(self) // other, self.kind, self.multiplier // other)

    def __rfloordiv__(self, other):
        return TracerInt(other // int(self), self.kind, self.multiplier)  # not tracked