# Campus Hub wireframes

These low-fidelity wireframes document the layouts and navigation of the submission build. Brackets indicate actions. Signed-in views share a navigation header with links to Campus events, Bulletin board, Lost & Found, Study groups, and My profile.

## Home and accounts

```text
+-------------------------------------------------------------------+
| Campus Hub  [Events] [Bulletin] [Lost & Found] [Study groups]      |
|                                                   [Log in] [Sign up] |
+-------------------------------------------------------------------+
| Find your place on campus                                         |
| [Create an account] [Browse events] [Read announcements]          |
|                                                                   |
| Coming next                                                       |
| Borrowing and lending                                             |
+-------------------------------------------------------------------+

      [Sign up]                    [Log in]             [My profile]
      Username                     Username             Username (read-only)
      Password                     Password             First name
      Confirm password                                  Last name
      [Create account]             [Log in]             [Save changes]
```

The signed-in home greets the student by first name or username and offers **Add an event**. **My profile** and **Log out** replace the guest account links.

## Campus events

```text
+-------------------------------------------------------------------+
| Campus events                    [My subscriptions] [Add an event]|
| [Previous]           Month and year                        [Next] |
| Category [All v] [Filter]                                         |
+-------------------------------------------------------------------+
| Mon      Tue      Wed      Thu      Fri      Sat      Sun         |
| Dates and events on the monthly calendar                          |
+-------------------------------------------------------------------+
| Agenda                                                            |
| Event name | Time | Category | Location [View map] [Edit if owner]|
+-------------------------------------------------------------------+
```

The event form takes a name, location, category, start time, optional end time and description. **My subscriptions** shows category follow/unfollow controls and an upcoming feed.

## Bulletin board and Lost & Found

```text
+-------------------------------+-----------------------------------+
| Bulletin board     [Post]     | Lost & Found      [Report an item]|
| Announcement title            | Lost / Found              Resolved|
| Message and author            | Item name and location            |
| [Edit if author]              | Description and author            |
|                               | [Resolve] [Delete] if author     |
| [Previous] [Next]             | [Previous] [Next]                 |
+-------------------------------+-----------------------------------+
```

Bulletin posting uses a title and message. The report form uses an item name, lost/found type, location and description. Deleting a report opens a confirmation page before the delete action is submitted.

## Study groups

```text
+-------------------------------------------------------------------+
| Study groups                                      [Create a group]|
+-------------------------------------------------------------------+
| Course code          Group name          Member count             |
| Creator                                      [Join] or [Leave]    |
+-------------------------------------------------------------------+

      New study group
      Group name
      Course
      [Create group]
```

Guests can browse study groups, bulletin posts and reports. Actions requiring an account direct the visitor to log in or are shown only when signed in.
