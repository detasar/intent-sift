import itertools
import json
import unittest

from intent_sift import Observation, Settings, evaluate


def observation(key="choice", **changes):
    values = dict(key=key, summary="Choose output format", impact="medium",
                  resolution="user", question="Which format?")
    values.update(changes)
    return Observation.from_mapping(values)


class PolicyTests(unittest.TestCase):
    def test_pending_choice_holds_without_spending_question_budget(self):
        pending = observation("pending", impact="high", awaiting_reply=True,
                              delegated_default="PDF")
        result = evaluate([pending, observation("separate", impact="low")],
                          Settings(visibility="high"))
        held, other = result.decisions
        self.assertEqual((held.disposition, held.dependent_action), ("hold", "hold"))
        self.assertIsNone(held.question)
        self.assertIsNone(held.assumption)
        self.assertTrue(held.visible)
        self.assertFalse(other.visible)
        self.assertEqual(result.selected_question, "separate")
        self.assertEqual(result.independent_work, "proceed")
        self.assertFalse(result.grants_authorization)

    def test_pending_correction_and_default_do_not_clear_wait(self):
        for must_wait in (False, True):
            pending = observation(awaiting_reply=True, must_wait=must_wait)
            result = evaluate([pending])
            self.assertEqual(result.decisions[0].dependent_action, "hold")
            corrected = observation(resolution="resolved", question=None,
                                    awaiting_reply=True, must_wait=must_wait)
            result = evaluate([corrected])
            self.assertEqual(result.decisions[0].disposition, "resolved")
            self.assertEqual(result.decisions[0].dependent_action,
                             "hold" if must_wait else "proceed")
            self.assertFalse(result.grants_authorization)
        self.assertEqual(evaluate([observation()]),
                         evaluate([observation(awaiting_reply=False)]))
        self.assertEqual(evaluate([observation()]).selected_question, "choice")

    def test_pending_field_requires_boolean_and_supported_resolution(self):
        for value in (None, 0, 1, "false", [], {}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                observation(awaiting_reply=value)
        for resolution in ("context", "local", "research"):
            with self.subTest(resolution=resolution), self.assertRaises(ValueError):
                observation(awaiting_reply=True, resolution=resolution)
        with self.assertRaises(ValueError):
            observation(awaiting_reply=True, question=None)

    def test_mapping_and_json(self):
        item = observation()
        self.assertEqual(Observation.from_mapping(json.loads(item.to_json())), item)
        settings = Settings.from_mapping(json.loads(Settings().to_json()))
        result = json.loads(evaluate([item], settings).to_json())
        self.assertEqual(result["selected_question"], "choice")
        self.assertFalse(result["grants_authorization"])

    def test_unusable_inputs_fail(self):
        for change in ({"impact": "urgent"}, {"summary": " "}, {"key": ""},
                       {"resolution": "guess"}, {"question": None},
                       {"must_wait": "false"}, {"material_choice": 1},
                       {"summary": "x" * 241}, {"extra": True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                observation(**change)
        for value in (None, {}, {"key": "a"}):
            with self.assertRaises(ValueError):
                Observation.from_mapping(value)
        for value in ({"visibility": "all"}, {"strategy": []},
                      {"ownership": {"high": "user"}}, {"unknown": 1}):
            with self.assertRaises(ValueError):
                Settings.from_mapping(value)
        with self.assertRaises(ValueError):
            evaluate([observation(), observation()])
        with self.assertRaises(ValueError):
            evaluate([{}])

    def test_visibility_all_thresholds_independent_of_asking(self):
        impacts = ("low", "medium", "high")
        items = [observation(key=i, impact=i) for i in impacts]
        for threshold in impacts:
            result = evaluate(items, Settings(visibility=threshold))
            self.assertEqual({d.key for d in result.decisions if d.visible},
                             set(impacts[impacts.index(threshold):]))
            self.assertEqual(result.selected_question, "high")
        result = evaluate([observation(impact="low")], Settings(visibility="high"))
        self.assertFalse(result.decisions[0].visible)
        self.assertEqual(result.decisions[0].disposition, "ask")

    def test_default_ownership_and_explicit_delegation(self):
        for impact, expected in (("low", "assume"), ("medium", "assume"), ("high", "ask")):
            decision = evaluate([observation(impact=impact, delegated_default="PDF")]).decisions[0]
            self.assertEqual(decision.disposition, expected)
        self.assertEqual(evaluate([observation()]).decisions[0].disposition, "ask")
        settings = Settings(ownership={"low": "user", "medium": "user", "high": "agent"})
        self.assertEqual(evaluate([observation(impact="high", delegated_default="PDF")], settings)
                         .decisions[0].disposition, "assume")
        self.assertEqual(evaluate([observation(delegated_default="PDF")], settings)
                         .decisions[0].disposition, "ask")

    def test_nonmaterial_high_choice_can_use_delegated_default(self):
        decision = evaluate([observation(impact="high", material_choice=False,
                                         delegated_default="PDF")]).decisions[0]
        self.assertEqual(decision.assumption, "PDF")
        self.assertEqual(decision.disposition, "assume")

    def test_strategy_controls_inspection_before_question(self):
        expected = {"practical": {"context"}, "detailed": {"context", "local"},
                    "research": {"context", "local", "research"}}
        for strategy, sources in expected.items():
            for source in ("context", "local", "research"):
                result = evaluate([observation(resolution=source)], Settings(strategy=strategy))
                self.assertEqual(result.decisions[0].disposition,
                                 "inspect" if source in sources else "ask")

    def test_resolved_context_never_reasked(self):
        result = evaluate([observation(resolution="resolved", impact="high")])
        self.assertEqual(result.decisions[0].disposition, "resolved")
        self.assertIsNone(result.selected_question)

    def test_one_question_deterministic_priority(self):
        items = [observation("z", impact="high"), observation("a", impact="high"),
                 observation("b", impact="medium")]
        for permutation in itertools.permutations(items):
            result = evaluate(permutation)
            self.assertEqual(result.selected_question, "a")
            self.assertEqual([d.key for d in result.decisions], ["a", "z", "b"])
            self.assertEqual([d.disposition for d in result.decisions], ["ask", "hold", "hold"])
            self.assertEqual(sum(d.question is not None for d in result.decisions), 1)

    def test_explicit_hold_and_independent_work_survive_preferences(self):
        for resolution in ("user", "resolved", "context"):
            result = evaluate([observation(impact="high", must_wait=True,
                                           resolution=resolution, delegated_default="PDF")],
                              Settings(ownership=dict.fromkeys(("low", "medium", "high"), "agent")))
            self.assertEqual(result.decisions[0].dependent_action, "hold")
            self.assertEqual(result.independent_work, "proceed")
            self.assertFalse(result.grants_authorization)

    def test_missing_question_does_not_invent_choice(self):
        result = evaluate([observation(resolution="research", question=None)])
        self.assertEqual(result.decisions[0].disposition, "hold")
        self.assertEqual(result.decisions[0].dependent_action, "hold")


if __name__ == "__main__":
    unittest.main()
