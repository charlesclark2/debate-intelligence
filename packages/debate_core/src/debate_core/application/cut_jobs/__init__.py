"""A student's cut job: its record, the tub's half that starts and reads it, the worker's half that runs it.

ADR-0021 (1) and `v1-e42-t02`. :mod:`~debate_core.application.cut_jobs.record` is the job and its rules,
:mod:`~debate_core.application.cut_jobs.service` what a student's routes call,
:mod:`~debate_core.application.cut_jobs.student_cuts` what the coach's pages of students' cuts call,
:mod:`~debate_core.application.cut_jobs.runner` what the worker calls,
:mod:`~debate_core.application.cut_jobs.limits` the deadlines and counts the runner puts around `find`'s and
`cut`'s own services, and :mod:`~debate_core.application.cut_jobs.worker_settings` the worker's settings.
"""
