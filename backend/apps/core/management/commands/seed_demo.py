from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.accounts.services import DEMO_EMAILS
from apps.bookings.models import Booking
from apps.catalog.models import Session

FULL_SESSION = "Tea in Silence"
GUEST_EMAIL = "guest@demo.example"

# title, summary, description, category, days from now, UTC hour, minutes, capacity, rupees
SESSIONS = [
    (
        "First Light Meditation",
        "A quiet half hour before the day starts asking things of you.",
        "We sit together before sunrise, cameras optional. Ten minutes settling the body, "
        "fifteen in open awareness, five to come back slowly.\n\nGood for complete beginners. "
        "Bring a cushion or a firm chair, and a shawl if your room is cold.",
        "meditation", 2, 0, 30, 40, 0,
    ),
    (
        "Slow Hatha for Stiff Backs",
        "Long holds and plenty of props, for people who sit for a living.",
        "A floor-based class that works through the hips, hamstrings and upper back. Every pose "
        "is shown with a gentler option first.\n\nKeep two cushions and a belt or scarf nearby. "
        "Tell me about injuries at the start and I will adapt the sequence.",
        "yoga", 3, 13, 60, 18, 399,
    ),
    (
        "Pranayama: The Four Foundations",
        "Learn four classical breathing practices and when to use each one.",
        "We cover ujjayi, nadi shodhana, bhramari and kapalabhati: what each is for, how to do "
        "it safely, and who should skip it.\n\nYou leave with a twelve-minute daily routine. "
        "Please avoid a heavy meal for two hours beforehand.",
        "breathwork", 5, 14, 75, 24, 599,
    ),
    (
        "Singing Bowls at Dusk",
        "Lie down, put on headphones and let the sound do the work.",
        "An hour of Himalayan bowls and tanpura, recorded in stereo and played live. There is "
        "nothing to learn and nothing to get right.\n\nHeadphones make a real difference here. "
        "Dim the lights and keep a blanket close.",
        "sound", 6, 13, 60, 30, 499,
    ),
    (
        "Eating with the Seasons",
        "Simple Ayurvedic kitchen habits for the winter months.",
        "A practical talk on seasonal food: what to cook, what to ease off, and how to use the "
        "spices you already own.\n\nThe last twenty minutes are for questions. This is general "
        "wellbeing guidance and does not replace medical advice.",
        "ayurveda", 8, 11, 60, 50, 299,
    ),
    (
        "Reading the Gita, Chapter Two",
        "A slow, unhurried reading with room for doubt and discussion.",
        "We read a few verses aloud, look at two translations side by side, then talk. No "
        "Sanskrit or particular belief needed.\n\nThe group stays small so that everyone "
        "gets to speak.",
        "philosophy", 9, 14, 90, 12, 0,
    ),
    (
        "Yoga Nidra for Deep Rest",
        "Guided rest between waking and sleep. The only pose is lying down.",
        "A full forty-five minute rotation of awareness, practised lying down from beginning "
        "to end. Most people get up feeling as if they had napped.\n\nWear something warm, since "
        "the body cools as it rests.",
        "yoga", 11, 15, 45, 35, 249,
    ),
    (
        "Trataka: Candle Gazing",
        "Steady the eyes and the mind tends to follow.",
        "An old concentration practice using a single flame. We work in short rounds with rest "
        "in between, then sit in silence.\n\nYou need a candle, a dark room and a safe surface. "
        "Not suitable if you have epilepsy or a recent eye condition.",
        "meditation", 13, 15, 45, 20, 349,
    ),
]


class Command(BaseCommand):
    help = "Create the demo accounts and sample sessions (safe to re-run)."

    @transaction.atomic
    def handle(self, *args, **options):
        self._account("user", "Demo Seeker", User.Role.USER, "")
        creator = self._account(
            "creator",
            "Demo Creator",
            User.Role.CREATOR,
            "Sample teacher account. Sign in with it to try the creator dashboard.",
        )
        self._full_session(creator)
        now = timezone.now()
        if Session.objects.filter(creator=creator, starts_at__gt=now).exclude(
            title=FULL_SESSION
        ).exists():
            self.stdout.write("Demo sessions already present.")
            return
        for title, summary, text, category, days, hour, minutes, capacity, rupees in SESSIONS:
            start = (now + timedelta(days=days)).replace(
                hour=hour, minute=30, second=0, microsecond=0
            )
            Session.objects.create(
                creator=creator,
                title=title,
                summary=summary,
                description=text,
                category=category,
                starts_at=start,
                ends_at=start + timedelta(minutes=minutes),
                duration_minutes=minutes,
                capacity=capacity,
                price_paise=rupees * 100,
                meeting_url="https://example.com/demo-room",
                status=Session.Status.PUBLISHED,
            )
        self.stdout.write(f"Created {len(SESSIONS)} demo sessions.")

    def _full_session(self, creator):
        """One sold-out session, so the waitlist can be tried straight away."""
        now = timezone.now()
        if Session.objects.filter(
            creator=creator, title=FULL_SESSION, starts_at__gt=now
        ).exists():
            return
        start = (now + timedelta(days=4)).replace(hour=12, minute=30, second=0, microsecond=0)
        session = Session.objects.create(
            creator=creator,
            title=FULL_SESSION,
            summary="One pot of tea and an hour without a word.",
            description="We brew, pour and drink together in silence, then share a few words at the "
            "end. Places are few on purpose, so it fills up quickly.\n\nHave your favourite tea "
            "and a cup ready.",
            category="meditation",
            starts_at=start,
            ends_at=start + timedelta(minutes=60),
            duration_minutes=60,
            capacity=1,
            price_paise=0,
            meeting_url="https://example.com/demo-room",
            status=Session.Status.PUBLISHED,
        )
        guest = User.objects.filter(email=GUEST_EMAIL).first() or User.objects.create_user(
            email=GUEST_EMAIL, name="Demo Guest"
        )
        Booking.objects.create(
            user=guest, session=session, status=Booking.Status.CONFIRMED, amount_paise=0
        )

    @staticmethod
    def _account(kind, name, role, bio):
        user = User.objects.filter(email=DEMO_EMAILS[kind]).first()
        return user or User.objects.create_user(
            email=DEMO_EMAILS[kind], name=name, role=role, bio=bio
        )
