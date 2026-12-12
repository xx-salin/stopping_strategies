from otree.api import Bot, Submission

from . import (
    C, Welcome, BotScreening, Attn_Lines, Attn_Cafewall, Attn_Can, Attn_Words, Instructions,
    Round, StrategyPreference, Numeracy, Demographics, Feedback, Results, LinkToProlific,
)

WHY = 'This is a placeholder answer that is at least fifty characters long.'


class PlayerBot(Bot):
    def play_round(self):
        if self.round_number == 1:
            yield Submission(
                Welcome,
                dict(prolific_id='A' * 24, browser_first='Test, Chrome 1+', isLeaving=False),
                check_html=False)
            yield Submission(BotScreening, dict(recaptcha_response=C.TESTING_SKIP_TOKEN),
                             check_html=False)
            yield Submission(Attn_Lines, dict(lines=1), check_html=False)
            yield Submission(Attn_Cafewall, dict(cafewall=2), check_html=False)
            yield Submission(Attn_Can, dict(can='red'), check_html=False)
            yield Submission(Attn_Words, dict(words=', '.join(C.COMPLICATED_WORDS)), check_html=False)
            yield Submission(Instructions, check_html=False)

        # every round: the belief elicitation
        yield Submission(
            Round,
            dict(belief_successes=1.0, belief_failures=1.0, belief_freq=50,
                 round_focus_events='[]', round_blur_count=0, round_time_ms=1000),
            check_html=False)

        if self.round_number == C.NUM_ROUNDS:
            yield Submission(
                StrategyPreference,
                dict(pref_strategy=1, pref_play=1, pref_strategy_why=WHY, pref_play_why=WHY,
                     pref_focus_events='[]'),
                check_html=False)
            yield Submission(Numeracy, dict(num_choir=25, num_dice5=30, num_loaded=20),
                             check_html=False)
            yield Submission(Demographics,
                             dict(Demographics_Sex=1, Demographics_Age=30, stats_skill=4),
                             check_html=False)
            yield Submission(Feedback, dict(OpenFeedback=''), check_html=False)
            yield Submission(Results, check_html=False)
            yield Submission(LinkToProlific, check_html=False)
