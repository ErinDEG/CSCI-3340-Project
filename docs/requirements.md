# Campus Hub requirements

Campus Hub gives students one place to discover campus activities, share announcements, report lost or found items, and organize study groups. The following requirements describe the current submission scope. See the [user stories](user-stories.md) for acceptance criteria and the [user guide](user-guide.md) for manual verification.

## Functional requirements

| ID | Requirement | Verification |
| --- | --- | --- |
| F01 | A visitor can register with a unique username and matching valid passwords. Registration starts an authenticated session. Returning students can log in and log out. | `core` account test and account walkthrough |
| F02 | A signed-in student can view their username and edit their own first and last names. Guests are directed to log in. | `core` account test |
| F03 | A signed-in student can browse events by month, filter by category, and open a map search for an event's location. | `events` calendar and creation tests |
| F04 | A signed-in student can post an event with a name, location, start time and category. An event's author can edit it. The end time, when supplied, must be later than the start time. | `events` validation, creation and author tests |
| F05 | A signed-in student can follow or unfollow Academic, Sports, Civil and Clubs, and view upcoming events in followed categories. | `events` subscription tests |
| F06 | Guests can read announcements in newest-first order. Signed-in students can post announcements, and authors can edit their own. | `bulletin` access, posting, editing and pagination tests |
| F07 | Guests can browse lost and found reports. Signed-in students can create a report, and its author can resolve it or delete it after confirmation. | `lost_found` list, create, resolve and delete tests |
| F08 | Guests can browse study groups. Signed-in students can create, join and leave groups. Creating a group automatically adds its creator as a member. | `study_groups` creation, access and membership tests |

## Non-functional requirements

| ID | Requirement | Verification |
| --- | --- | --- |
| NF01 | Mutation requests identify the signed-in user. Server-side ownership checks protect editing, resolving and deleting another student's content. | Run the role and ownership tests. Verify with two separate student accounts. |
| NF02 | Browser requests that change data use Django's CSRF protection. User-entered announcement text renders as text. | Run the CSRF and escaping tests. |
| NF03 | A fresh checkout starts with Python 3.10+, the declared Django dependency and SQLite. The committed migrations create the database schema with no additional local schema changes. | Follow the README setup, then run `check`, `migrate`, and `makemigrations --check --dry-run`. |
| NF04 | List pages limit the amount of content returned at once. Announcements and lost-and-found reports show at most 10 records per page. | Add more than 10 records and check the page controls and counts. |
| NF05 | Event scheduling uses the configured campus time zone, with `America/Chicago` as the default. | Run the time-zone test and compare a displayed event time with the value entered. |
| NF06 | Core workflows have regression tests that can run together against a disposable test database. | Run the test command in the README. |

## Application roles

| Role | Access in the current build |
| --- | --- |
| Guest | View home, bulletin, Lost & Found, and study groups. Register or log in. Campus events require login. |
| Signed-in student | View the calendar, follow categories, create records, manage their own profile, and join or leave study groups. |
| Record author | Edit their own events and announcements. Resolve or delete their own lost-and-found reports. Author access is determined per record. |
| Django staff or superuser | Access the Django admin according to Django staff and model permissions. The ordinary student flows use the same ownership rules for all accounts. |

## Deferred items

BorrowBuddy, comments and reactions, study-group reminders, and the recommended personal task scheduler and emergency-contact shortcuts are outside the implemented scope. Full-text search and image uploads for Lost & Found are future enhancements. The application is set up for a local classroom demo.
