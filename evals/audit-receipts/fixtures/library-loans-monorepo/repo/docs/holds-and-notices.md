# Holds and notices

## Holds

Staff place a hold for a patron on a title, to be picked up at the desk's branch. Holds on a title are
filled in the order they were placed.

When an item is checked in and someone is waiting for its title, the desk marks the first hold in line
ready and asks staff to put the item on the hold shelf. The hold then waits on the shelf for 7 days that
the pickup branch is open (`HOLD_SHELF_DAYS`), so a closed Sunday or holiday doesn't shorten a patron's
time to collect it. The hold-ready notice gives the last day to pick it up.

Each night the worker expires ready holds whose pickup date has passed. Their item goes to the next
patron in line, who gets a hold-ready notice, or back on the shelf if nobody is waiting.

## Notices

Patrons choose, at the desk, whether to get notices by email or by text message. A patron who chooses
text messages needs a mobile number on their record.

| Notice | Sent when |
| --- | --- |
| Hold ready | A hold is filled, at check-in or when the hold before it expires |
| Overdue | The night after an item's due date |
| Lost item billed | A loan reaches 28 days overdue |

Notices are queued in the outbox and sent by the worker's last job each night. A notice the gateway
refuses stays queued and is tried again on the next run.
