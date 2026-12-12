# SecureLearn Project Scope

## Purpose

SecureLearn is a learning management system for cybersecurity awareness. It organizes learning material into courses, lessons, and quizzes, and provides student progress tracking and administrative content management.

## Student capabilities

- Sign in to access the learning catalogue and course content.
- Browse active courses and view their published lessons and quizzes.
- Read lessons and mark them as complete.
- Take published quizzes and receive a score and feedback.
- Review saved quiz attempts and results.
- Track course completion based on required published lessons and quizzes.

A lesson is complete when the learner marks it complete. A quiz is complete only when the learner reaches its configured passing score. Failed attempts remain in history but do not count toward course progress.

## Administrative capabilities

- Manage courses and lessons.
- Manage quizzes and their settings.
- Maintain a centralized question bank.
- Manage learner accounts and access.
- Review activity, feedback, notifications, and saved results.
- Create and restore content backups.

## Technology and deployment scope

The application uses Flask, Jinja templates, vanilla JavaScript, PostgreSQL, and Gunicorn. Deployment assets are maintained for Docker, virtual machines, Kubernetes, and hybrid environments.

A deployment configuration or plan is not proof of a completed deployment. Acceptance must be supported by current runtime checks and retained evidence.

## Exclusions

The current application does not include payments, certificates, live chat, assignments, file submissions, badges, leaderboards, or learning groups. It is not a SOC/SIEM platform, threat-intelligence service, vulnerability scanner, or penetration-testing tool.
