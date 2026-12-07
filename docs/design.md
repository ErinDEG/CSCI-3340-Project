# Campus Hub design

Campus Hub uses Django's URL dispatch, views, forms and templates. The `config` app composes the routes and settings. `core` owns the home page, registration and self-service profile. The `events`, `bulletin`, `lost_found` and `study_groups` apps own their respective models, forms, views and tests. Django serves shared navigation from `base.html` and persists application data in SQLite.

| App | Entry point | Business rules |
| --- | --- | --- |
| `core` | `/` | Django authentication validates registration and login. Profile changes apply to the current user. |
| `events` | `/events/` | Login is required. A category can be followed once per user. A new event requires a valid schedule and category. Its author can edit it. |
| `bulletin` | `/bulletin/` | Signed-in students can read the newest-first board and post. Editing requires ownership. |
| `lost_found` | `/lost-found/` | Browsing and posting require login. Only the author can resolve or delete their report. |
| `study_groups` | `/study-groups/` | Browsing, creation, and membership changes require login. Each membership belongs to one student and one group. |

## UML use-case view

The author role is assigned for each record. Any signed-in student can become an author by creating a record.

```mermaid
flowchart LR
    Guest["«actor» Guest"]
    Student["«actor» Signed-in student"]
    Author["«actor» Record author"]

    subgraph Hub["Campus Hub"]
        Preview([Explore the sample calendar and feature demos])
        Browse([Browse boards and study groups])
        Account([Register or log in])
        Profile([Edit own profile])
        Calendar([Browse events and follow categories])
        Create([Post an event, announcement, or report])
        Groups([Create, join, or leave a study group])
        Edit([Edit own event or announcement])
        Manage([Resolve or delete own Lost & Found report])
    end

    Guest --- Preview
    Guest --- Account
    Student --- Browse
    Student --- Profile
    Student --- Calendar
    Student --- Create
    Student --- Groups
    Author -. "Signed-in student with ownership" .-> Student
    Author --- Edit
    Author --- Manage
```

## UML class diagram

`User` is Django's built-in account model. `EventSubscription` stores a category preference, independent of individual events. Django manages the join table for study group memberships.

```mermaid
classDiagram
    class User {
        username
        first_name
        last_name
    }
    class Event {
        name
        desc
        location
        starts_at
        ends_at
        category
        map_url
    }
    class EventSubscription {
        category
    }
    class Announcement {
        title
        body
        created_at
    }
    class Report {
        item_name
        kind
        description
        location
        resolved
    }
    class StudyGroup {
        name
        course
    }

    User "0..1" -- "0..*" Event : submits
    User "1" -- "0..*" EventSubscription : follows
    User "0..1" -- "0..*" Announcement : authors
    User "1" -- "0..*" Report : authors
    User "0..1" -- "0..*" StudyGroup : creates
    User "0..*" -- "0..*" StudyGroup : joins
```

## UML sequence diagram

The Lost & Found workflow shows all four database operations and the ownership boundary.

```mermaid
sequenceDiagram
    actor Student
    participant Browser
    participant Views as Lost & Found views
    participant DB as Django ORM and SQLite

    Student->>Browser: Fill in a new report
    Browser->>Views: POST report form with CSRF token
    Views->>Views: Require login and validate form
    Views->>DB: Create report linked to current user
    Views-->>Browser: Redirect to report list
    Browser->>Views: GET report list
    Views->>DB: Read reports for the requested page
    Views-->>Browser: Render report list

    Student->>Browser: Mark report resolved
    Browser->>Views: POST resolve action
    Views->>DB: Find report by ID and current author
    alt User owns report
        Views->>DB: Set resolved to true
        Views-->>Browser: Redirect to report list
    else Report is missing or belongs to another user
        Views-->>Browser: Return 404
    end

    Student->>Browser: Open Delete and confirm
    Browser->>Views: GET confirmation then POST delete
    Views->>DB: Find report by ID and current author
    alt User owns report
        Views->>DB: Delete report
        Views-->>Browser: Redirect to report list
    else Report is missing or belongs to another user
        Views-->>Browser: Return 404
    end
```
