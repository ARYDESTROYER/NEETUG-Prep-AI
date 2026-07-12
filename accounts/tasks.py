from celery import shared_task

from accounts.services import purge_expired_guest_learners


@shared_task
def purge_expired_guests(grace_days: int = 7, batch_size: int = 100) -> dict[str, int]:
    return purge_expired_guest_learners(grace_days=grace_days, batch_size=batch_size)
