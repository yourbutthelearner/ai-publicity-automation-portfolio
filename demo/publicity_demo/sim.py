"""Simulated infrastructure. There is deliberately NO smtplib/imaplib/socket use anywhere in this package."""
import random
from .common import iso, sha256


class MailboxDisconnect(Exception):
    pass


class SimClock:
    def __init__(self, start_epoch):
        self.t = start_epoch

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += max(0, s)


class SimMailbox:
    """Stands in for the read-only IMAP scan done before every send."""
    def __init__(self, replied=(), scan_seconds=60, disconnect_during=None):
        self.replied = {r.lower() for r in replied}
        self.scan_seconds = scan_seconds
        self.disconnect_during = disconnect_during   # message id whose first scan attempt drops mid-way
        self._dropped = False

    def scan(self, clock, msg_id):
        if self.disconnect_during == msg_id and not self._dropped:
            self._dropped = True
            clock.sleep(self.scan_seconds * 2)       # time wasted before the server drops the connection
            raise MailboxDisconnect("server shutting down")
        clock.sleep(self.scan_seconds)
        return set(self.replied)


class SimSMTP:
    """Accepts everything with code 250 and keeps a 'Sent folder'. Never opens a socket."""
    def __init__(self, clock):
        self.clock, self.sent_folder, self.n = clock, [], 0

    def send(self, msg):
        clock = self.clock
        clock.sleep(4)
        self.n += 1
        mid = f"<sim-{self.n:04d}@demo.invalid>"
        self.sent_folder.append({"message_id": mid, "to": msg["to"], "subject": msg["subject"], "body": msg["body"]})
        return {"smtp_code": 250, "message_id": mid, "timestamp": iso(clock.now())}
