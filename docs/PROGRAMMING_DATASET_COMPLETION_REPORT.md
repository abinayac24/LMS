# Programming Dataset Completion Report

Sequential authoring and completion log for the 10 programming courses under `datasets/courses/`.

## 1. CPP-101 — C++ Programming (`datasets/courses/cpp-programming`)

- **Course ID & Directory**: `CPP-101` (`datasets/courses/cpp-programming`)
- **Modules & Lessons Completed**: 18 modules, 54 sections, 93 lessons (129 quiz questions with answer keys, 18 assignments with 100-point rubrics and reference solutions, 18 downloadable module source files)
- **Content QA Result**: PASS (`problems=0`, `36504` prose words, `minWords=300`, `medianWords=343`, `9` videos, `80` doc links)
- **Code Examples**: `112` passed, `0` failed, `0` blocked (`1` `not_runnable`: `CMakeLists.txt` build configuration)
- **Runtime & Version**: `g++ (GCC) 13.5.0` (`gcc:13`)
- **ZIP Path**: `datasets/courses/cpp-programming/dist/cpp-programming-agnohire-course-package-v1.0.zip`
- **ZIP Size**: `229115` bytes
- **SHA-256**: `a83057f8b87b239e367f02eeed549cc46137aa27a3dc4500b54d60972db3e374`
- **Package Validation**: PASS (`agnohire-course-package` 1.0, 112 ZIP entries)
- **Import Validation**: PASS (isolated `lms_browser` rig `progcourse-uni`, `startStatus=202`, `importSeconds=13`, `courseId=88d081f8-738d-4e2d-a4d3-4477ec1afa3d`, counts `[18,18]` modules, `[54,54]` sections, `[93,93]` lessons, `lessonBodiesAndResourcesIdentical=true`)
- **Student Visibility Result**: PASS (`studentSeesCourse=true`, `studentTotalLessons=[93,93]`, `studentLessonBodiesIdentical=true`, `studentDownloadedFiles(sha256 ok)=[18,18]`)
- **Final Status**: `COMPLETE`
- **Outstanding Issues**: None

## 2. JS-101 — JavaScript Programming (`datasets/courses/javascript-programming`)

- **Course ID & Directory**: `JS-101` (`datasets/courses/javascript-programming`)
- **Modules & Lessons Completed**: 18 modules, 53 sections, 96 lessons (155 quiz questions with answer keys, 18 assignments with 100-point rubrics and reference solutions, 18 downloadable module source files)
- **Content QA Result**: PASS (`problems=0`, `36437` prose words, `minWords=300`, `medianWords=333`, `8` videos, `57` doc links)
- **Code Examples**: `126` passed, `0` failed, `0` blocked (`3` `not_runnable`: multi-file ESM snippet and browser DOM/localStorage snippets)
- **Runtime & Version**: `v22.24.0` (`node:22-alpine`)
- **ZIP Path**: `datasets/courses/javascript-programming/dist/javascript-programming-agnohire-course-package-v1.0.zip`
- **ZIP Size**: `238781` bytes
- **SHA-256**: `8540a4555ce79b27ec2d56f458d2bd18aada5551ac168fe1d016fe1f5a5acffc`
- **Package Validation**: PASS (`agnohire-course-package` 1.0, 115 ZIP entries, `testzip: None`)
- **Import Validation**: PASS (isolated `lms_browser` rig `progcourse-uni`, `startStatus=202`, `importSeconds=18`, `courseId=7c93bc31-37e6-47bd-89c8-6bc3fc161a76`, counts `[18,18]` modules, `[53,53]` sections, `[96,96]` lessons, `lessonBodiesAndResourcesIdentical=true`)
- **Student Visibility Result**: PASS (`studentSeesCourse=true`, `studentTotalLessons=[96,96]`, `studentLessonBodiesIdentical=true`, `studentDownloadedFiles(sha256 ok)=[18,18]`)
- **Final Status**: `COMPLETE`
- **Outstanding Issues**: None

## 3. SQL-101 — SQL and Database Programming (`datasets/courses/sql-database-programming`)

- **Course ID & Directory**: `SQL-101` (`datasets/courses/sql-database-programming`)
- **Modules & Lessons Completed**: 16 modules, 47 sections, 83 lessons (124 quiz questions with answer keys, 16 assignments with 100-point rubrics and reference solutions, 16 downloadable module SQL script bundles)
- **Content QA Result**: PASS (`problems=0`, `33165` prose words, `minWords=300`, `medianWords=328`, `0` videos, `38` doc links)
- **Code Examples**: `83` passed, `0` failed, `0` blocked (`0` `not_runnable`)
- **Runtime & Version**: `PostgreSQL 16.16 (Debian 16.16-1.pgdg13+1)` (`postgres:16`)
- **ZIP Path**: `datasets/courses/sql-database-programming/dist/sql-database-programming-agnohire-course-package-v1.0.zip`
- **ZIP Size**: `203480` bytes
- **SHA-256**: `8176402195da6f933a6abaf3e9937e4cb61a9fed14f281d5fe7859f8fe8216e0`
- **Package Validation**: PASS (`agnohire-course-package` 1.0, 100 ZIP entries, `testzip: None`)
- **Import Validation**: PASS (isolated `lms_browser` rig `progcourse-uni`, `startStatus=202`, `importSeconds=14`, `courseId=f1e386d2-842e-4510-92e2-2eeb2db4880e`, counts `[16,16]` modules, `[47,47]` sections, `[83,83]` lessons, `lessonBodiesAndResourcesIdentical=true`)
- **Student Visibility Result**: PASS (`studentSeesCourse=true`, `studentTotalLessons=[83,83]`, `studentLessonBodiesIdentical=true`, `studentDownloadedFiles(sha256 ok)=[16,16]`)
- **Final Status**: `COMPLETE`
- **Outstanding Issues**: None

## 4. CS-101 — C# Programming (`datasets/courses/csharp-programming`)

- **Course ID & Directory**: `CS-101` (`datasets/courses/csharp-programming`)
- **Modules & Lessons Completed**: 18 modules, 53 sections, 92 lessons (131 quiz questions with answer keys, 18 assignments with 100-point rubrics and reference solutions, 18 downloadable module source bundles)
- **Content QA Result**: PASS (`problems=0` offline QA, `39301` prose words, `minWords=301`, `medianWords=344`, `0` videos, `61` doc links; `learn.microsoft.com` returned Akamai HTTP `429` on burst link check while updated EF Core and Minimal API URLs returned `HTTP/1.1 200 OK` individually)
- **Code Examples**: `101` passed, `0` failed, `0` blocked (`2` `not_runnable`: external NuGet EF Core `DbContext` and ASP.NET Core `WebApplication` reference snippets)
- **Runtime & Version**: `.NET SDK 8.0.428` (`mcr.microsoft.com/dotnet/sdk:8.0`)
- **ZIP Path**: `datasets/courses/csharp-programming/dist/csharp-programming-agnohire-course-package-v1.0.zip`
- **ZIP Size**: `246972` bytes
- **SHA-256**: `3306e4bb0dc2b7580418ae36e1182bfa2d8c04edb729873db5ff453ed35f8824`
- **Package Validation**: PASS (`agnohire-course-package` 1.0, 111 ZIP entries, `testzip: None`)
- **Import Validation**: PASS (isolated `lms_browser` rig `progcourse-uni`, `startStatus=202`, `importSeconds=13`, `courseId=8dd01916-8040-4ffc-9c66-e8251049f470`, counts `[18,18]` modules, `[53,53]` sections, `[92,92]` lessons, `lessonBodiesAndResourcesIdentical=true`)
- **Student Visibility Result**: PASS (`studentSeesCourse=true`, `studentTotalLessons=[92,92]`, `studentLessonBodiesIdentical=true`, `studentDownloadedFiles(sha256 ok)=[18,18]`)
- **Final Status**: `COMPLETE`
- **Outstanding Issues**: None

## 5. PHP-101 — PHP Programming (`datasets/courses/php-programming`)

- **Course ID & Directory**: `PHP-101` (`datasets/courses/php-programming`)
- **Modules & Lessons Completed**: 18 modules, 54 sections, 106 lessons (166 quiz questions with answer keys, 18 assignments with 100-point rubrics and reference solutions, 18 downloadable module source bundles; capstone: "Capstone Project: Helpdesk Ticket System"; final quiz: "Final Assessment: PHP Programming")
- **Content QA Result**: PASS (`problems=0` including live link check, `59659` prose words, `minWords=309`, `medianWords=530`, 7 videos, 99 doc links; the MySQL manual link was replaced by the PDO SQLite manual because dev.mysql.com answers automated clients with HTTP 403)
- **Code Examples**: `205` passed, `0` failed, `0` blocked (`1` `not_runnable`: the `public/index.php` front controller, which needs a web server)
- **Runtime & Version**: `PHP 8.3.37 (cli) (NTS)` (`php:8.3-cli-alpine`), SQLite through PDO (no MySQL extensions)
- **ZIP Path**: `datasets/courses/php-programming/dist/php-programming-agnohire-course-package-v1.0.zip`
- **ZIP Size**: `391817` bytes
- **SHA-256**: `f59e1e6bc0beb3c95eb26e84e2284206dacca002862d9f4a35ffac54f909c608` (equals the `.sha256` sidecar)
- **Package Validation**: PASS (`agnohire-course-package` 1.0, 125 ZIP entries, `testzip: None`, exactly one ZIP in `dist/`)
- **Import Validation**: PASS (isolated `lms_browser` rig `progcourse-uni`, `startStatus=202`, `importSeconds=13`, `courseId=e71d29f1-6c75-45c6-b0ac-214dcc8e94e1`, counts `[18,18]` modules, `[54,54]` sections, `[106,106]` lessons, `lessonBodiesAndResourcesIdentical=true`)
- **Student Visibility Result**: PASS (`studentSeesCourse=true`, `studentTotalLessons=[106,106]`, `studentLessonBodiesIdentical=true`, `studentDownloadedFiles(sha256 ok)=[18,18]`)
- **Final Status**: `COMPLETE`
- **Outstanding Issues**: None
