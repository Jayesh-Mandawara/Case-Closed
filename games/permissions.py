def can_access_room(user, room) -> bool:
    if not user or not user.is_authenticated:
        return False

    return (
        user.is_staff
        or room.host_id == user.pk
        or room.participants.filter(user_id=user.pk).exists()
    )
