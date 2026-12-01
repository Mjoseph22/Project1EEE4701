# Optional graduate-extension feasibility

Required technical verification is complete for the tested contract; the manual demo and personal/team reviews remain outstanding. The full optional extension is not claimed.

Completed supporting analysis: coverage/occupancy_histogram.png compares the actual 2,000-draw baseline and improved normal-traffic occupancy distributions with uniform. This is descriptive; the process is not independent draws because occupancy and burst sequencing retain state.

A mathematically valid proposed constrained experiment is DEPTH forced write-only, non-reset cycles followed by a simultaneous request. From any legal occupancy a correct FIFO is full after at most DEPTH such writes, so the named corner full-with-read occurs with probability 1 within DEPTH+1 draws. Random data can remain unconstrained. This bound requires forced enables and no reset; it does not describe the current probabilistic eight-mode sequencer. The proposed experiment has not been separately run.

Coverage-versus-mutation correlation would require independently measured mutation campaigns for comparable intermediate suites/seeds, not associating one final 8/8 score with every intermediate percentage. No such correlation is claimed. Given already-complete released detection and unavailable hidden faults, a meaningful broader correlation study would need more permitted fault diversity. Preserve this separation from mandatory results.
