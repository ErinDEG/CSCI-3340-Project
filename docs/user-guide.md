# Campus Hub user guide

Follow the [README setup](../README.md#run-locally) and start Django. Open <http://127.0.0.1:8000/>. The welcome page shows a sample calendar and feature demos. Sign in to browse live content or use any feature.

## Accounts

1. Choose **Sign up**, enter a username and matching passwords, and submit. Campus Hub signs you in.
2. Open **My profile** to update your first and last names. Your username stays the same.
3. Use **Log out** when you finish. You can log back in with your username and password.

## Appearance

Choose **Theme** in the header to switch between Light, Dark, and System. System follows your device’s appearance setting. Your browser remembers the choice.

## Signed-in homepage

The homepage shows up to three events starting today or within the next six days, along with the latest three announcements. RSVP directly from an event card. **Your plans** shows your next five RSVPs and the study groups you’ve joined.

## Campus events

1. Sign in and select **Campus events**. Use the previous and next month controls to change months. Search by name, venue, or description and use the category filter to narrow the calendar and agenda.
2. Choose **Add an event**, enter a name, location, start time and category, then save. If you add an end time, enter one after the start time.
3. In the agenda, select **View map** to open the location in Google Maps. Use the edit action on an event you authored to correct it.
4. Open **My subscriptions**. Follow a category and confirm that an upcoming event in that category appears in your feed. Unfollow to remove those events from your feed.
5. Choose **RSVP** on an upcoming event. Open **My RSVPs** to see upcoming events and past RSVPs. Choose **Cancel RSVP** to remove a response.

## Bulletin board

Open **Bulletin board** to browse the newest announcements. Search by title or message, or filter by category. While signed in, post a title, category, and message. Use **Edit announcement** to update your post. To remove it, choose **Delete announcement** and confirm.

## Lost & Found

1. Open **Lost & Found** and search by item name or description. Filter by report type, status, or campus location. The list starts with open reports.
2. Choose **Report an item** and enter its type, name, location, and description. You can add a photo. A Lost report opens **Possible matches**, which shows open Found reports with a similar name or the same location.
3. Use **Claim item** on a Found report and describe a distinguishing detail. The claimant and the finder can open **Item claims** to reply and arrange pickup.
4. Choose **Edit report** to correct details or replace the photo. After an item is returned, choose **Mark resolved**. Switch to the Resolved filter to find and reopen the report. Resolved claims remain readable and reopen for replies when the report reopens.
5. Choose **Delete report** and confirm to remove your report and its claims.

## Study groups

Open **Study groups** to see each group’s member count, meetup location, start and end times, and duration. When you create a group, enter the meetup location and times. You are automatically enrolled in a group you create. Use **Join** or **Leave** for membership changes. Once you’ve joined, use **Members** to see the roster by username.

Search by course or group name. Choose **My groups** under **Show** to limit the results to groups you’ve joined.

If you created a group, choose **Edit meetup** to reschedule it or **Set meetup** to schedule an older group. Choose **Delete group** and confirm to remove it and its memberships.

Choose **Open group** from the directory or a joined group under **Your plans** to read and post messages. Members can delete their own posts. Organizers can edit group details, moderate messages, and remove members. Use **Allow rejoin** to restore a removed student’s ability to join. Leaving a group ends discussion access for regular members. Organizers retain moderation access and can rejoin to post.

## EasyBorrow

1. Open **EasyBorrow** to browse available items. Use **Listing type** and **Sort by** to narrow and order the results. Choose **Marketplace** to see items for sale.
2. Sign in and choose **Inquire about item** to start a private conversation. Both students can choose a conversation from **Inquiries** and send messages in the box at the bottom. Arrange any payment in person.
3. Choose **List an item** and select a category and listing type. **Borrowing** is free, **Renting** supports a set price or a price per period, and **Selling** requires a fixed asking price. Borrowing and renting can specify an optional duration in days, weeks, months, or semesters.
4. After handing over the item, choose **Mark borrowed**, **Mark rented**, or **Mark sold**. It disappears from the available listings. To list it again, use **Mark available** from the detail page or **My listings**.
5. Choose **Delete listing** and confirm to permanently remove your listing and its associated inquiries.

## Classroom demo with two accounts

Create a report as the first account. In a separate browser session, log in as a second account and verify it can read the report but has no resolution or deletion controls. Use the first account to complete those actions. Repeat the ownership check for event and announcement editing. Use a future event when demonstrating subscriptions. Start with disposable demo data because confirming report deletion removes that record.

If pages fail to load after updating the project, rerun the migrations from the README. If no tests are found when running from the repository root, use the README's app-labeled test command.
