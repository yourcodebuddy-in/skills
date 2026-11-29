# 4. Calendar dates are library-local strings

Date: 2025-08-20. Status: accepted.

## Context

Due dates, pickup dates and fine dates are days on the library's calendar, not instants. A `Date` set to
midnight UTC turns into the previous evening in Chicago, and comparing instants for "is it overdue"
went wrong around daylight saving changes in our first prototype.

## Decision

Calendar dates are `YYYY-MM-DD` strings in the consortium's time zone (`TIME_ZONE`). "Today" comes from
`localDate(now, timeZone)`, and date arithmetic uses the helpers in `@shelfwise/circulation`. Instants,
such as when a hold was placed, are ISO 8601 strings in UTC.

## Consequences

- Dates compare as strings and need no time-zone handling after they are made.
- Code must never take a date from an instant's ISO string.
