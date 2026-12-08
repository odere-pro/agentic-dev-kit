# Subtly wrong code

Four faults pass most tests and most type checks. Check each one when you write or review code. The reviewer cites a fault as `subtly-wrong #N`.

1. **Dates and time zones:** a date made from a timestamp without its offset, a naive `now()` or `today()`, or a date compared with a datetime. Convert to one zone before you take the date. A date with only a year or a month is not the first day. Keep the precision or reject the value.
2. **Empty lists:** `any([])`, `all([])`, `max([])`, an index `[0]`, or a division by a count on a list that can be empty. Test the result for an empty list and for a missing element.
3. **Label drift:** a prompt version label or model name that differs from the code or the config. Look in docs, audit lines and traces. One constant gives the label for the run, the audit line and the results file. Code reads the model name from the config, not from a copy.
4. **Key fallback:** a default key or secret that code uses when the environment variable is empty. Outside synthetic runs this blocks the change. A missing key stops the run or shows as a flagged state.
