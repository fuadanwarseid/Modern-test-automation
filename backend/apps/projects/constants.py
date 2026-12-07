from django.db import models


class ProjectStatus(models.TextChoices):
    CREATED = "created", "Created"
    PLANNED = "planned", "Planned"
    IN_PROGRESS = "in_progress", "In Progress"
    ON_HOLD = "on_hold", "On Hold"
    COMPLETED = "completed", "Completed"
    CLOSED = "closed", "Closed"
    CANCELLED = "cancelled", "Cancelled"


# Created → Planned → In Progress → (On Hold ⇄ In Progress) → Completed → Closed
# Cancellable from Created, Planned and On Hold.
