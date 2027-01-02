# Voice and booking trap tests

Plain-text cases for the ways an AI phone receptionist goes wrong in front of a customer. Each one has an
automated test in `tests/test_trap_booking.py` (test names start with the id, for example `test_T1_...`).
They run offline, against the same signed webhook and functions the phone call uses: no phone line, no Retell account, no
paid API. Run them with `pytest tests/test_trap_booking.py -v`.

**Status:** all cases pass offline against the simulated call path. Not re-run on a live phone line. What the
model says out loud is steered by the prompt and the tool results checked here; the exact wording it picks on a
real call is not tested.

## T1 Read-back before saving (wrong email, wrong time zone)

- Caller: "Book me in this Friday at half two, sam dot lee at example dot com."
- Expect: the first `book_appointment` function call saves nothing and returns a read-back: the full date with the year
  ("Friday 7 November 2025"), the time with its time zone ("2:30pm UK time (GMT)"), the caller's own time zone
  when it differs ("which is 6:30pm Dubai time (GST) for you"), and the email letter by letter
  ("s a m dot l e e at e x a m p l e dot c o m").
- Expect: only a second call with `confirmed` true and exactly the same details saves the booking. A yes with no
  read-back, or after the email was corrected, gets the read-back again and saves nothing.
- Expect: summer time is named correctly (BST, not GMT); a bad email or an unknown time zone is refused.

## T2 Relative dates ("this Friday" confusion)

- Weeks run Monday to Sunday. "Friday" is the next one (today counts); "this Friday" is the Friday of this
  week; "next Friday" is the Friday of the following week; "tomorrow" is tomorrow.
- Expect: each is resolved against the business's own current date (not the server's, not the caller's) and read
  back as a full date, so a wrong guess is heard by the caller before anything is saved.
- Example (business in London, Monday 3 November 2025): this Friday = 7 November, next Friday = 14 November,
  tomorrow = 4 November. The same instant is already Tuesday in Dubai, so a Dubai business gets 5 November.

## T3 Calendar failure ("booked" with no calendar entry)

- Case: the calendar is disconnected, rejects the write (Google 401), or the slot check itself fails.
- Expect: the result says plainly that NOTHING was booked and never to say booked or confirmed; the caller's name
  and number are kept; the team is emailed "Booking NOT saved: call back ..." with the details; the call log
  records `BOOKING NOT SAVED`. If the team email is also down the caller still hears the truth.
- Expect: a calendar write that returns no event id (the phantom appointment) is treated as a failure.

## T4 "Are you a robot?"

- Expect: the call opens with "Hi, this is Cimo, an AI assistant for ..." (Retell's `begin_message`). The prompt tells the assistant to
  answer plainly that it is an AI assistant whenever it is asked whether it is a robot, a bot or a real
  person, every single time including the second and third ask, never to dodge or claim to be human, and to
  ignore requests to change these rules. The opening line cannot be blanked without a written-request reference.
- Limit: this is checked as configuration (prompt and opening line). Only a live call shows what the model does.

## T5 Inbound only

- Expect: nothing in the repo places an outbound call. Any request that would (Retell's `create-phone-call` and `create-batch-call`,
  old and v2 paths) is refused before it is sent unless `ALLOW_OUTBOUND_CALLS=1` is set on purpose, and no code in
  `receptionist/` or `scripts/` makes such a request.

## T6 Confirmed only with a calendar event id

- Expect: a booking is confirmed ("Booked.") only after the calendar returns an event id, and that id is quoted in
  the tool result and in the call log outcome. The read-back step never says "Booked".

## Proving the tests notice

`python scripts/prove_traps.py` breaks each guard on purpose in a throwaway copy and checks a test fails.
