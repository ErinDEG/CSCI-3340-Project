# Campus Hub

Campus Hub is a Django web app where students can share campus events and announcements, report lost or found items, and find study groups. The current build uses Django templates and a local SQLite database.

| Feature | What you can do |
| --- | --- |
| Accounts | Register, log in, edit your first and last names, and log out. |
| Campus events | Browse a monthly calendar and agenda, search by keyword, filter by category, RSVP and see your upcoming and past RSVPs, open a venue map, post or edit your own event, and follow categories. |
| Bulletin board | Search announcements or browse by category. Sign in to post, edit, or delete your own announcements. |
| Lost & Found | Search and filter reports, attach a photo, see possible matches, and claim found items privately. Edit, resolve, reopen, or delete your own reports. |
| Study groups | Search by course or name, schedule meetups, and message group members. Organizers can edit or delete their group, manage membership, and moderate the discussion. |
| EasyBorrow | Browse, filter, and sort free loans, paid rentals, and marketplace sales. Inquire privately, post items, set an optional borrowing or rental duration, and manage your own listings. |

EasyBorrow loans and payments are arranged in person. Bulletin comments, reactions, and study-group reminders are future enhancements.

## Run locally

Use Python 3.10 or newer. From the repository root, create and activate a virtual environment.

```sh
python -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell, activate it with `.\.venv\Scripts\Activate.ps1` instead. Then run:

```sh
python -m pip install -r requirements.txt
python app/manage.py migrate
python app/manage.py runserver
```

Open <http://127.0.0.1:8000/>. Signed-out visitors see the sample calendar and feature demos on the welcome page. Sign in or register to access the app. The default campus time zone is `America/Chicago`. Set `CAMPUS_TIME_ZONE` to change it for your local environment.

## Verify the build

From the repository root:

```sh
python app/manage.py check
python app/manage.py makemigrations --check --dry-run
python app/manage.py test core events bulletin lost_found study_groups borrow_buddy
```

For a short demonstration, sign in and create a test report in **Lost & Found**. Find the report in the list, mark it resolved, then choose **Delete** and confirm. Try opening a feature link in a signed-out window to see the welcome preview instead. See the [user guide](docs/user-guide.md) for a walkthrough of all features.

## Project documentation

- [Requirements and application roles](docs/requirements.md)
- [User stories and acceptance criteria](docs/user-stories.md)
- [UML diagrams and architecture](docs/design.md)
- [Wireframes](docs/wireframes.md)
- [Agile plan, contribution evidence, and submission checklist](docs/delivery.md)
- [Individual report template](docs/individual-report-template.md)
