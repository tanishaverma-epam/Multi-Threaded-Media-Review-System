# Database Design

## Entity Relationship Diagram

```
┌──────────────────┐       ┌──────────────────────────┐       ┌──────────────────┐
│      USERS       │       │        REVIEWS            │       │      MEDIA       │
├──────────────────┤       ├──────────────────────────┤       ├──────────────────┤
│ id (PK)          │───┐   │ id (PK)                  │   ┌───│ id (PK)          │
│ username (UQ)    │   │   │ user_id (FK → users.id)  │◄──┘   │ title            │
│ email (UQ)       │   └──▶│ media_id (FK → media.id) │       │ media_type       │
│ password_hash    │       │ rating                   │       │ genre            │
│ created_at       │       │ review_text              │       │ description      │
└──────────────────┘       │ created_at               │       │ release_year     │
                           │ updated_at               │       │ created_at       │
                           ├──────────────────────────┤       └──────────────────┘
                           │ UQ(user_id, media_id)    │
                           │ CHECK(rating >= 1 AND    │
                           │       rating <= 10)      │
                           └──────────────────────────┘
```

## ER Diagram (Mermaid)

```mermaid
erDiagram
    USERS ||--o{ REVIEWS : "writes"
    MEDIA ||--o{ REVIEWS : "receives"

    USERS {
        int id PK
        string username UK
        string email UK
        string password_hash
        datetime created_at
    }

    MEDIA {
        int id PK
        string title
        string media_type
        string genre
        text description
        int release_year
        datetime created_at
    }

    REVIEWS {
        int id PK
        int user_id FK
        int media_id FK
        float rating
        text review_text
        datetime created_at
        datetime updated_at
    }
```

## Relationships

| Relationship | Type | Description |
|---|---|---|
| User → Reviews | One-to-Many | A user can write many reviews |
| Media → Reviews | One-to-Many | A media item can have many reviews |

## Constraints

| Constraint | Table | Type | Purpose |
|---|---|---|---|
| `username` unique | Users | UNIQUE | Prevent duplicate usernames |
| `email` unique | Users | UNIQUE | Prevent duplicate registrations |
| `(user_id, media_id)` unique | Reviews | UNIQUE | One review per user per media |
| `rating >= 1 AND rating <= 10` | Reviews | CHECK | Valid rating range |
| `media_type IN (...)` | Media | CHECK | Only allowed media types |
| `user_id` → `users.id` | Reviews | FOREIGN KEY (CASCADE) | Referential integrity |
| `media_id` → `media.id` | Reviews | FOREIGN KEY (CASCADE) | Referential integrity |

## Indexes

| Index | Table | Columns | Purpose |
|---|---|---|---|
| `ix_users_username` | Users | username | Fast username lookups |
| `ix_users_email` | Users | email | Fast email lookups |
| `ix_media_title` | Media | title | Fast title search |
| `ix_media_type_genre` | Media | media_type, genre | Fast type+genre filtering |
| `ix_review_media_id` | Reviews | media_id | Fast review lookups by media |
| `ix_review_user_id` | Reviews | user_id | Fast review lookups by user |

## Cascade Behaviour

When a User is deleted, all their Reviews are automatically deleted (CASCADE).
When a Media item is deleted, all its Reviews are automatically deleted (CASCADE).
This prevents orphaned reviews in the database.