# Programming Dataset Validation Report

Recorded gate-by-gate verification evidence for each course (Gates 1–5).

| Course ID | Directory | Content QA | Code Execution (Pass/Fail/Blocked) | Runtime | Package Validation | Import Validation | Student Visibility | Final Status | Outstanding Issues |
|---|---|---|---|---|---|---|---|---|---|
| `CPP-101` | `cpp-programming` | PASS (`problems=0`, 93 lessons, 89 unique links ok) | `112 / 0 / 0` (`1` `not_runnable`: CMake file) | `g++ (GCC) 13.5.0` (`gcc:13`) | PASS (`v1.0`, 229115 B, `a83057f8...db3e374`) | PASS (`lms_browser`, `202`, 13s, `18/54/93` exact) | PASS (`93/93` lessons, `18/18` files SHA-256 ok) | `COMPLETE` | None |
| `JS-101` | `javascript-programming` | PASS (`problems=0`, 96 lessons, 65 unique links ok) | `126 / 0 / 0` (`3` `not_runnable`: multi-file ESM & browser DOM) | `v22.24.0` (`node:22-alpine`) | PASS (`v1.0`, 238781 B, `8540a455...5acffc`) | PASS (`lms_browser`, `202`, 18s, `18/53/96` exact) | PASS (`96/96` lessons, `18/18` files SHA-256 ok) | `COMPLETE` | None |
