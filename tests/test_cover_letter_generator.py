from unittest.mock import MagicMock, patch
from vacancy_pipeline.adapters.openai_cover_letter_generator import OpenAICoverLetterGenerator


def _make_response(content: str):
    msg = MagicMock()
    msg.content = content
    choice = MagicMock()
    choice.message = msg
    resp = MagicMock()
    resp.choices = [choice]
    return resp


@patch("vacancy_pipeline.adapters.openai_cover_letter_generator.OpenAI")
def test_generate_returns_text(mock_openai_cls):
    expected = "Dear Hiring Committee,\n\nI am pleased to apply..."
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = _make_response(expected)
    mock_openai_cls.return_value = mock_client

    gen = OpenAICoverLetterGenerator(api_key="test-key")
    result = gen.generate(
        cv_text="My CV",
        job_text="Policy Officer at DG JUST",
        template="Dear Hiring Committee, [ROLE TITLE]...",
        strengths=["Strong policy background"],
        gaps=["Limited legislative drafting experience"],
    )

    assert result == expected
    mock_client.chat.completions.create.assert_called_once()
    call_kwargs = mock_client.chat.completions.create.call_args.kwargs
    assert call_kwargs["temperature"] == 0.5
    user_msg = call_kwargs["messages"][1]["content"]
    assert "My CV" in user_msg
    assert "Policy Officer at DG JUST" in user_msg
    assert "Strong policy background" in user_msg
    assert "Limited legislative drafting experience" in user_msg


@patch("vacancy_pipeline.adapters.openai_cover_letter_generator.OpenAI")
def test_generate_returns_empty_on_all_failures(mock_openai_cls):
    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = Exception("API error")
    mock_openai_cls.return_value = mock_client

    gen = OpenAICoverLetterGenerator(api_key="test-key", max_retries=2)
    result = gen.generate("cv", "job", "template", [], [])

    assert result == ""
    assert mock_client.chat.completions.create.call_count == 2
