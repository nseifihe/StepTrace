# StepTrace task library

Ten CS1-level exercises for the StepTrace prototype. Each task is one JSON file; `index.json` lists them.
Run `python3 validate.py` to check that every reference solution passes its own tests.

## Schema

| Field | Meaning |
| --- | --- |
| `id` | File name and stable key. |
| `title`, `description` | Shown to the learner in the task row. |
| `function_name`, `signature` | The function the generated Python must define. The translator prompt supplies the signature, so it attributes to the task, not to a step. |
| `examples` | Two input/output pairs shown with the description. A subset of `tests`. |
| `tests` | Cases run on *Attribute and test*. `args` is the positional argument list; `expected` is compared after tuples are turned into lists. |
| `reference_pseudocode` | A complete step list that, when translated, produces zero orphan statements. Indentation marks loop and branch bodies. |
| `reference_solution` | Python that passes all tests. Used by `validate.py` and as a sanity target for the translator. |
| `omission_hooks` | For the attribution-accuracy evaluation: which reference step is the `branch`, `edge_case`, and `initialization` to drop. `null` when the task has no natural step of that kind. |
| `key_decisions` | The decisions that matter in this task (two or three). On *Attribute and test* the app checks who made each one, the learner or the model. `decision` and `question` are shown to the learner. `must_state` tells the checking model what content a step must give to count as stated. `why` is the reference reason for the tutor that judges the learner's explanation. `must_state` and `why` stay on the server. A decision names an idea, not a line, so another correct algorithm is not penalised. |

## Tasks

| id | Concepts | Branch to drop | Edge case to drop | Init to drop |
| --- | --- | --- | --- | --- |
| count_even_odd | loop, if/else, two counters | else branch | - | odd counter |
| sum_positive | loop, if, accumulator | if > 0 | - | total |
| find_max | loop, if, empty-list guard | if bigger | empty list | first element |
| count_vowels | loop over string, membership | if vowel | lowercase | count |
| is_palindrome | string clean-up, reverse, compare | return False | lowercase | remove spaces |
| fizzbuzz_list | range loop, if/elif chain | divisible by both | else str(n) | result list |
| grade_letter | if chain with thresholds | D branch | final F | - |
| count_words | dict, split, if/else | else set to 1 | lowercase | dict |
| remove_duplicates | list, set, membership | if not seen | - | seen set |
| average_above | two accumulators, division guard | if > threshold | count == 0 | count |

Six tasks cover all three omission types (find_max, count_vowels, is_palindrome, fizzbuzz_list, count_words, average_above). These match the six-exercise plan in the proposal's evaluation section. The remaining four are spares and candidates for the novice study.
