# Campus Hub user guide

Follow the [README setup](../README.md#run-locally) and start Django. Open <http://127.0.0.1:8000/>.

## Accounts

1. Choose **Sign up**, enter a username and matching passwords, and submit. Campus Hub signs you in.
2. Open **My profile** to update your first and last names. Your username stays the same.
3. Use **Log out** when you finish. You can log back in with your username and password.

## Campus events

1. Sign in and select **Campus events**. Use the previous and next month controls and the category filter to narrow the calendar and agenda.
2. Choose **Add an event**, enter a name, location, start time and category, then save. If you add an end time, enter one after the start time.
3. In the agenda, select **View map** to open the location in Google Maps. Use the edit action on an event you authored to correct it.
4. Open **My subscriptions**. Follow a category and confirm that an upcoming event in that category appears in your feed. Unfollow to remove those events from your feed.

## Bulletin board

Open **Bulletin board** to browse the newest announcements. Sign in to post a title and message. You can edit an announcement you wrote. Guests can read the board.

## Lost & Found

1. Open **Lost & Found**. Sign in and create a report with its type, item name, location and description.
2. Return to the list and find the report you just created.
3. Mark your report resolved when the item is returned or the issue is closed. The report remains listed with its new status.
4. To remove your own test report, use **Delete**, then confirm on the next page.

## Study groups

Open **Study groups** to browse groups and member counts. Sign in to create a group for a course. You are automatically enrolled in a group you create. Use **Join** or **Leave** for membership changes.

## Classroom demo with two accounts

Create a report as the first account. In a separate browser session, log in as a second account and verify it can read the report but has no resolution or deletion controls. Use the first account to complete those actions. Repeat the ownership check for event and announcement editing. Use a future event when demonstrating subscriptions. Start with disposable demo data because confirming report deletion removes that record.

If pages fail to load after updating the project, rerun the migrations from the README. If no tests are found when running from the repository root, use the README's app-labeled test command.
