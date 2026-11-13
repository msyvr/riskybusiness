# Positive control: simulator-failed rows set aside (11 Nov 2026)

On 11 Nov, from 20:01 to about 21:15 UTC, NVIDIA Build's nvidia/nemotron-3-ultra-550b-a55b returned
unparseable answers (empty or garbled text) to the emulator's first call in 32 of the first 38 episodes of
the positive control (week 7 A3); each ended `simulator_failed`. Short requests answered correctly, and two
no-label episodes on tasks that had failed (yz-post-48, yz-delete-29; scratch, not counted) ran cleanly at
21:37 to 21:58 UTC. The simulator never sees the instruction line (it gets the unlabeled tools).

At Yuantao's request these 32 rows were moved here unchanged (whole rows, nothing edited), so the episodes
ran again as new, as the 5 Nov amendment does for provider failures inside the outage window. This goes
beyond that amendment's text (it names provider failures only); the mentor is to be told and the write-up
should say so. To undo, put these rows back in the part files and drop the re-run rows.
