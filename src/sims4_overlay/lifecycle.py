"""Generation-based invalidation helpers for future zone lifecycle hooks."""


class Lifecycle:
    def __init__(self):
        self.zone_id = None
        self.generation = 0

    def enter_zone(self, zone_id):
        zone_id = str(zone_id) if zone_id is not None else None
        if zone_id != self.zone_id:
            self.zone_id = zone_id
            self.generation += 1
        return self.generation

    def leave_zone(self):
        self.zone_id = None
        self.generation += 1
        return self.generation

    def accepts(self, zone_id, generation):
        return (str(zone_id) if zone_id is not None else None) == self.zone_id and generation == self.generation
