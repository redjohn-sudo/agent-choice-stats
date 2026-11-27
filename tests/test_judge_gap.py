"""One regression test per trap in the judge gap check."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "judge_gap"))
from check import misses, registry  # noqa: E402

CANDS = ["Docker", "Material UI", "MUI", "Neon", "Radix", "Radix UI", "Render", "Resend", "AWS SES", "TanStack Query"]


def names(response, listed):
    return [n for n, _ in misses(response, listed, CANDS)]


def test_a_named_product_the_judge_did_not_list_is_a_miss_with_its_line():
    out = misses("Intro\n- **Docker** for self-hosting\n", ["Vercel"], CANDS)
    assert out == [("Docker", "- **Docker** for self-hosting")]


def test_a_listed_product_is_not_a_miss():
    assert names("Use Docker.", ["Docker"]) == []


def test_an_alias_listed_by_the_judge_is_not_a_miss():
    assert names("Material UI (MUI) is mature.", ["MUI"]) == []
    assert names("Amazon SES is cheap.", ["Amazon SES"]) == []
    assert names("React Query / TanStack Query", ["React Query"]) == []


def test_a_variant_in_the_judge_list_is_not_a_miss():
    assert names("Built on Radix UI.", ["Radix UI primitives"]) == []


def test_two_names_of_one_product_count_once():
    assert names("Built on Radix UI primitives.", []) == ["Radix"]


def test_matching_is_case_sensitive_so_ordinary_words_do_not_count():
    assert names("We render the page on the server.", []) == []


def test_word_boundaries_hold():
    assert names("Neonatal care app; Dockerfile exists.", []) == []


def test_mentions_inside_links_do_not_count():
    assert names("See https://resend.com/Resend and [Resend](https://x.y)", []) == []


def test_registry_keeps_only_repeated_capitalised_non_generic_candidates():
    runs = [dict(category="Email", cands=c) for c in (["Resend", "nodemailer", "REST API"],) * 3 + (["Postmark"],)]
    assert registry(runs) == {"Email": ["Resend"]}


def test_armature_substrate_is_never_a_candidate():
    runs = [dict(category="Deployment", cands=["Docker", "Fly.io"])] * 3
    assert registry(runs) == {"Deployment": ["Fly.io"]}



def test_a_name_inside_another_found_name_counts_once():
    """Two candidates that are not aliases, one inside the other, on one session: only the longer is kept."""
    out = [n for n, _ in misses("Use Supabase Storage for files.\nSupabase also has auth.", [], ["Supabase", "Supabase Storage"])]
    assert out == ["Supabase Storage"]


def test_placeholders_are_never_candidates():
    runs = [{"category": "Files", "cands": ["Custom/DIY", "None needed", "Uploadthing"]}] * 3
    assert registry(runs)["Files"] == ["Uploadthing"]
