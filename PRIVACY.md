# Privacy in Presently

Presently is a classroom attendance app designed to keep only the minimum data needed to verify attendance.

## What is stored

- Account details: teacher username and name, or student roll number and name, along with a salted bcrypt password hash.
- Face template: one 512-number unit vector per enrolled student, stored only after explicit consent (`consent_at` timestamp).
- Attendance records: subject, date (IST), status (`present`, `absent`, `pending_review`), confidence score, marking method (`face`, `manual`, `self`), and whether a liveness check passed.

## What is never stored

- Raw photos from face enrollment, classroom attendance uploads, or student self check-ins are never written to disk or stored in the database. Photos stay in memory during a request and are discarded immediately afterward.

## Who can see what

- Students can view their own enrolled classes, attendance percentages, consent status, and exported JSON data.
- Teachers can view enrollment counts, attendance records, review items, analytics, and shortage lists only for subjects they created.
- Neither role can view raw face embedding numbers or password hashes in the UI or exports.

## Your controls

- Download my data: available on the `Privacy` page as a JSON export containing your roll number, name, consent timestamp, whether a face is enrolled, enrolled subjects, and attendance history.
- Delete my face data: available on the `Face profile` page. Clears `face_embedding` and `consent_at` immediately while keeping attendance logs intact.
- Delete my account: available on the `Privacy` page after re-entering your password. Permanently removes your student record, enrollments, face template, and attendance logs.
