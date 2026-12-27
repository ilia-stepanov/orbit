"""orbit.evals: the exams of the assistant ('Prove it works', 'Ask the data').

The golden set itself lives in the top folder evals/; the code that loads it, scores the
search and the answers, grades with a model and gates a change lives here. The list of
modules grows as the iterations of the phase are written.

golden   load and check the golden set (evals/handbook_golden.json) and print its coverage
         ('Build a golden set')
retrieval_scores
         score the search alone on the golden set: hit rate, recall@k, precision@k, MRR,
         nDCG and MAP by chunk and by page, and search-side leaks ('Search scores')
answer_scores
         score the answers on the golden set with code: context recall/precision against the
         evidence, citations, behaviour by kind, leaks, the rough check, word overlap and
         embedding similarity; saves the answers for later grading ('Answer scores')
judge    grade the saved answers with a second model call: rubrics correctness (against
         the reference) and faithfulness (claim by claim against the chunks), pass or fail
         with a reason in a JSON form; compare with a person's marks ('A model as the grader')
harness  the whole exam in one command (search, answers, code checks, grader) with a
         versioned scorecard and a reply cache; compare two scorecards; the gate with the
         rules of evals/gate.toml ('The eval harness and the gate')
sql_exam the SQL exam of the data questions: the question library split once into an exam
         half (44) and an examples half (43) in evals/sql_split.json, result sets compared by
         written rules (strict and lenient, notes in evals/sql_exam_notes.json), exact match
         for contrast, named variants and two caches, reports in
         evals/reports/sql-exam-<name>.json ('An exam made of your own queries')
"""
