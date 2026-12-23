"""Form endpoint pages"""

from __future__ import annotations

import datetime as dt
import random
from threading import Lock
from time import sleep

from ionbus_utils.general import timestamped_unique_id
from ionbus_utils.logging_utils import logger

from ionbus_flapi import (
    FlapiEnum,
    FlapiForwardPage,
    FlapiPage,
    FormComponent,
    FormElement,
    HtmlComponent,
    get_request_context,
    prepare_route,
    register_api_endpoint,
    register_endpoint,
)

MODULE_NAME = "Forms"
HTML_DESCRIPTION = """<li> Form endpoints demonstrating FormComponent.
"""
CHAT_HISTORY: dict = {}
CHAT_INFO: dict = {}
USER_CHAT_MAP: dict = {}
CHAT_LOCK = Lock()

# List of random words to use in responses
WORDS = [
    "absolutely",
    "perhaps",
    "certainly",
    "maybe",
    "indeed",
    "questionable",
    "interesting",
    "curious",
    "remarkable",
    "fascinating",
    "intriguing",
    "mysterious",
    "puzzling",
    "perplexing",
    "baffling",
    "enigmatic",
    "wonderful",
    "amazing",
    "astonishing",
    "surprising",
    "extraordinary",
    "incredible",
    "unbelievable",
    "fantastic",
    "marvelous",
    "spectacular",
]


def initialize() -> None:
    """Initialize Form Endpoints."""
    # HTML form
    register_endpoint(
        MODULE_NAME,
        "Html Form",
        html_form,
        ep_description="""A simple HTML Form with several different
        form elements.""",
    )

    # Javascript forms
    register_endpoint(
        MODULE_NAME,
        "Simple JS Form",
        simple_js_form,
        ep_description="""A simple JS Form. This has examples of
        returning an error or redirecting on save.""",
    )

    register_endpoint(
        MODULE_NAME,
        "Javascript Form",
        js_form,
        ep_description="""A javascript form with many different element
        types.""",
    )

    register_endpoint(
        MODULE_NAME,
        "OptionSuggestions",
        option_form,
        ep_description="Compare a call and a put on different tickers.",
    )
    for handler in (suggest_options, compare_options):
        register_api_endpoint(
            MODULE_NAME,
            handler.__name__,
            handler,
            methods=["POST"],
            register_api_docs=False,
        )

    register_endpoint(
        MODULE_NAME,
        "forward page",
        forward_page,
        ep_description="forward page",
        # Don't list this page because it's a secondary page
        show_in_dir=False,
        show_in_dropdown=False,
    )

    # Chat forms
    register_endpoint(
        MODULE_NAME,
        "Fake Chat",
        fake_chat_form,
        ep_description="""A chat form to hook up to an AI bot.""",
    )

    register_endpoint(
        MODULE_NAME,
        "Chat Form",
        actual_chat_js_form,
        ep_description="""A chat form to hook up to an AI bot.""",
        # Don't list this page because it's a secondary page
        show_in_dir=False,
        show_in_dropdown=False,
    )

    # Registering form endpoints.
    register_api_endpoint(
        MODULE_NAME,
        "form_only_submit",
        form_only_submit,
        methods=["POST"],
        register_api_docs=False,
    )

    # for chat forms:
    register_api_endpoint(
        MODULE_NAME,
        "chat_function",
        chat_function,
        methods=["POST", "GET"],
        register_api_docs=False,
    )


# ##### ############# # #####
# ##### # HTML FORM # # #####
# ##### ############# # #####


def html_form() -> FlapiPage:
    """Form using raw HTML components and <form action="submit">"""
    # Create page
    # Get options and defaults from the results of the last form submission
    strategies = ["one", "two", "three"]
    params = get_request_context().args
    checkbox = "checkbox" in params
    strat = params.get("strat", strategies[0])
    free_text = params.get("freeText")
    really_big = params.get("reallyBig")
    search_box = params.get("searchBox")
    multibox = {x: y for x, y in params.items() if "multibox_" in x}

    form = FormComponent(
        elements=[
            # Drop down
            # (has values listed and no `box` parameter)
            FormElement(
                name="Options",
                default=strat,
                values=strategies,
                label="Options Dropdown",
            ),
            # text box
            # (has `box=True`)
            FormElement(
                name="freeText",
                default=free_text,
                box=True,
                label="Text Box",
            ),
            # Text box with default choices
            # (has `box=True` and `values` parameter)
            FormElement(
                name="searchBox",
                default=search_box,
                values=[
                    "thing1",
                    "thing2",
                    "thing3",
                    "apple",
                    "cherry",
                    "lemon",
                    "lollipop",
                ],
                box=True,
                label="Search Box",
            ),
            # Check box
            # (has `checkbox=True`)
            FormElement(
                name="checkbox",
                default=checkbox,
                checkbox=True,
                label="Checkbox",
            ),
            # Multi checkbox
            # (has `checkbox=True` and `values` list of dictionaries)
            FormElement(
                name="multibox",
                default=multibox,
                values=[
                    {"name": "option1", "label": "Option 1"},
                    {"name": "option2", "label": "Option 2"},
                ],
                checkbox=True,
                label="Multiple Checkboxes",
            ),
            # Large text area
            # (has `text_area_dim` set.)
            FormElement(
                name="reallyBig",
                default=really_big,
                text_area_dim=(5, 40),
                label="Large Text Box",
            ),
        ],
        # This tells the form to put every item in a table so it looks pretty.
        table=True,
    )
    return FlapiPage(
        title="HTML Form",
        objects=[
            HtmlComponent(
                html="""The purpose of this page is to show how to setup a
            form that asks the user questions and then get the values that are
            returned.<p> After selecting whatever values and options you want,
            click submit to see the values on the page. <p>"""
            ),
            form,
            HtmlComponent(html=f"We have these values:<pre>{params}</pre>")
            if params
            else None,
        ],
    )


# ############################################
# # Simple and complicated  Javascript Forms #
# ############################################


def simple_js_form() -> FlapiPage:
    """Form using raw HTML components and <form action="submit">"""
    # Create page
    # Get options and defaults from the results of the last form submission
    params = get_request_context().args
    redirect_checked = "redirect" in params
    return_error_checked = "return_error" in params
    form = FormComponent(
        elements=[
            FormElement(
                name="name",
                label="Name",
                box=True,
            ),
            FormElement(
                name="email",
                label="Email",
                box=True,
            ),
            FormElement(
                name="messagebox",
                label="Message",
                text_area_dim=(5, 40),
            ),
            FormElement(
                name="category",
                label="Category",
                values=["General", "Support", "Feedback", "Other"],
            ),
            FormElement(
                name="redirect",
                default=redirect_checked,
                checkbox=True,
                label="redirect",
            ),
            FormElement(
                name="return_error",
                default=return_error_checked,
                checkbox=True,
                label="Return an error",
            ),
        ],
        name="simple_js_form",
        js_save_function=prepare_route(MODULE_NAME, "form_only_submit"),
        # By default, status of save will be flashed on screen.
        js_results=False,
        # Put the form elements in a table to keep everything nicely lined up.
        table=True,
    )
    return FlapiPage(
        title="Javascript Form",
        objects=[
            HtmlComponent(html="""Simple page for testing.<p>"""),
            form,
        ],
    )


def js_form() -> FlapiPage:
    """Form using raw HTML components and <form action="submit">"""
    # Create page
    # Get options and defaults from the results of the last form submission
    strategies = ["one", "two", "three"]
    params = get_request_context().json
    checkbox = "checkbox" in params
    strat = params.get("strat", strategies[0])
    free_text = params.get("freeText")
    really_big = params.get("reallyBig")
    search_box = params.get("searchBox")

    form = FormComponent(
        elements=[
            # Drop down
            FormElement(
                name="Options",
                default=strat,
                values=strategies,
                label="Options Dropdown",
            ),
            # text box
            FormElement(
                name="freeText",
                default=free_text,
                box=True,
                label="Text Box",
            ),
            # Text box with default choices
            FormElement(
                name="searchBox",
                default=search_box,
                values=[
                    "thing1",
                    "thing2",
                    "thing3",
                    "apple",
                    "cherry",
                    "lemon",
                    "lollipop",
                ],
                box=True,
                label="Search Box",
            ),
            # Check box
            FormElement(
                name="checkbox",
                default=checkbox,
                checkbox=True,
                label="Checkbox",
            ),
            # Large text area
            FormElement(
                name="reallyBig",
                default=really_big,
                text_area_dim=(5, 40),
                label="Large Text Box",
            ),
        ],
        js_save_function=prepare_route(MODULE_NAME, "form_only_submit"),
        # Show the results of the save function.
        js_results=True,
        # Put the form elements in a table to keep everything nicely lined up.
        table=True,
    )
    return FlapiPage(
        title="Javascript Form",
        objects=[
            HtmlComponent(
                html="""The purpose of this page is to show how to setup a
            form that asks the user questions and then push the saved
            values to function in python.

            <p> After selecting whatever values and options you want,
            click submit.<p>"""
            ),
            form,
        ],
    )


# Synthetic strikes and premiums per share, all for the same expiration.
SAMPLE_OPTIONS = {
    "AAPL": {"call": {180: 8.20, 190: 3.45}, "put": {180: 2.90, 190: 7.85}},
    "MSFT": {"call": {410: 11.60, 420: 6.15}, "put": {410: 5.80, 420: 10.40}},
    "GOOG": {"call": {140: 5.30, 145: 2.75}, "put": {140: 2.50, 145: 5.10}},
}


def option_form() -> FlapiPage:
    """Use searchable tickers to populate call and put dropdowns."""
    elements = []
    for side in ("call", "put"):
        elements.extend([
            FormElement(
                name=f"{side}_ticker",
                label=f"{side.title()} ticker",
                box=True,
                values=sorted(SAMPLE_OPTIONS),
                placeholder="Type or choose a ticker",
                extra_element='required autocomplete="off"',
            ),
            FormElement(
                name=f"{side}_option",
                label=f"{side.title()} option",
                values=[],
                extra_element="required",
            ),
        ])
    form = FormComponent(
        name="optionForm",
        elements=elements,
        js_suggest_function=prepare_route(MODULE_NAME, "suggest_options"),
        js_suggest_fields=["call_ticker", "put_ticker"],
        js_save_function=prepare_route(MODULE_NAME, "compare_options"),
        save_button_text="Compare",
        js_results=True,
    )
    return FlapiPage(
        title="Compare a Call and a Put",
        objects=[
            HtmlComponent(
                html="""
                <p>Choose different tickers for the call and the put.
                All contracts expire in June 2027. Premiums are fictional and
                shown per share.</p>
                <style>
                #optionForm {
                    display: grid;
                    gap: 0.5rem 1.5rem;
                    max-width: 42rem;
                }
                #optionForm input, #optionForm select { padding: 0.4rem; }
                #optionForm label { font-weight: bold; }
                #optionForm > div { grid-column: 1 / -1; }
                #optionForm #response { display: none; }
                @media (min-width: 44rem) {
                    #optionForm { grid-template-columns: 1fr 1fr; }
                    #optionForm label[for=put_ticker] { grid-area: 1 / 2; }
                    #put_ticker { grid-area: 2 / 2; }
                    #optionForm label[for=put_option] { grid-area: 3 / 2; }
                    #put_option { grid-area: 4 / 2; }
                }
                </style>
            """
            ),
            form,
        ],
    )


def _ticker(fields: dict, side: str) -> str:
    value = fields.get(f"{side}_ticker")
    return value.strip().upper() if isinstance(value, str) else ""


def _contracts(ticker: str, side: str) -> dict[str, float]:
    strikes = SAMPLE_OPTIONS.get(ticker, {}).get(side, {})
    return {
        f"{ticker} {strike} {side.title()}": premium
        for strike, premium in strikes.items()
    }


def suggest_options() -> dict:
    """Return only calls for the call ticker and puts for the put ticker."""
    fields = get_request_context().json.get("formData", {})
    suggestions = {}
    for side in ("call", "put"):
        choices = _contracts(_ticker(fields, side), side)
        suggestions[f"{side}_option"] = {
            contract: f"{contract} — ${premium:.2f}"
            for contract, premium in choices.items()
        }
    return suggestions


def compare_options() -> dict:
    """Validate the ticker and option type before comparing premiums."""
    fields = get_request_context().json.get("formData", {})
    if _ticker(fields, "call") == _ticker(fields, "put"):
        return {"error": True, "message": "Choose two different tickers."}
    premiums = {}
    for side in ("call", "put"):
        contract = fields.get(f"{side}_option")
        choices = _contracts(_ticker(fields, side), side)
        if not isinstance(contract, str) or contract not in choices:
            return {"error": True, "message": f"Choose a valid {side}."}
        premiums[contract] = choices[contract]
    call, put = premiums.values()
    return {
        "Premiums per share": {
            name: f"${price:.2f}" for name, price in premiums.items()
        },
        "Difference (call minus put)": round(call - put, 2),
    }


def form_only_submit() -> dict:
    """Handle form submission."""
    data = get_request_context().json

    # Process the form data
    if data.get("formData", {}).get("return_error", False):
        # Simulate an error
        logger.error("Simulating an error")
        do_redirect = False
        response_dict = {
            FlapiEnum.STATUS: FlapiEnum.ERROR,
            FlapiEnum.MESSAGE: "Error: You asked for an error so here it is",
        }
    else:
        response_dict = {
            FlapiEnum.MESSAGE: "Form submitted successfully",
            FlapiEnum.DATA: data,
        }
        if do_redirect := data.get("formData", {}).get("redirect", False):
            # Redirect to another page
            url = prepare_route(MODULE_NAME, "forward_page")
            logger.info(f"Redirecting to another page {url}")
            response_dict[FlapiEnum.REDIRECT_URL] = url
    logger.info(f"{do_redirect=} {response_dict=!s} {data=}")
    return response_dict


def forward_page() -> FlapiPage:
    """A page to which we get forwarded."""
    return FlapiPage(
        title="Forwarded Page",
        objects=[
            HtmlComponent(
                html="""<h2>Success</h2>
            <button onclick="goBack()">Go Back</button>

            <script>
            function goBack() {
            window.history.back();
            }
            </script>
            """
            )
        ],
    )


# ########## ############## ##########
# ########## # Chat Forms # ##########
# ########## ############## ##########


def fake_chat_form() -> FlapiPage:
    """This page will list what chats are available and allow the user to
    pick one or create a new one."""
    # username_extra returns the username from the proxy server.
    # Falls back to "anonymous" for non-Windows systems without proxy.
    current_user = get_request_context().username_extra or "anonymous"
    params = get_request_context().args
    model = params.get("model")
    name = params.get("name")
    if model is not None or name is not None:
        if model is None or name is None:
            raise RuntimeError("Missing model or name")
        # create a new chat
        chat_id = timestamped_unique_id()
        logger.info(f"Creating new chat {chat_id} for {current_user}")
        html_info = (
            f"{name} - {model} : "
            f"{dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        with CHAT_LOCK:
            CHAT_INFO[chat_id] = html_info
            CHAT_HISTORY[chat_id] = []
            USER_CHAT_MAP.setdefault(current_user, []).append(chat_id)
        return FlapiForwardPage(
            prepare_route(MODULE_NAME, f"Chat_Form?chat_id={chat_id}")
        )
    models = [
        "Fraude 3.7",
        "GPT 4-Oh-No",
        "Clod 3 OOPS",
        "Drama 3",
        "Gemini 1.5 Amateur",
        "Mistrial Large",
        "PaLM-Tree 2: Coconut Edition",
        "Bard-Out-of-Tune",
        "Co-Pilot Light",
        "Croak 1.5",
        "Falcon 180B-ish",
        "Bernie Bot 4",
        "Whimper",
    ]
    chat_ids = USER_CHAT_MAP.setdefault(current_user, [])
    form = FormComponent(
        elements=[
            # text box
            FormElement(
                name="name",
                box=True,
                label="Chat Name",
            ),
            # Drop down
            FormElement(
                name="model",
                default=models[0],
                values=models,
                label="Models",
            ),
        ],
        table=True,
    )
    chat_list = ""
    for chat_id in chat_ids:
        # Get the chat info
        with CHAT_LOCK:
            link = prepare_route(MODULE_NAME, f"Chat_Form?chat_id={chat_id}")
            chat_list += f'<li> <a href="{link}">{CHAT_INFO[chat_id]}</a>'
    return FlapiPage(
        title="Chat Creation History Page",
        objects=[
            HtmlComponent(html="""Welcome to the fake chat page."""),
            HtmlComponent(
                html=f"""<h2>Existing Chats</h2><ul>{chat_list}</ul>"""
            )
            if chat_list
            else None,
            HtmlComponent(html="""<h2>Create a new chat</h2>"""),
            form,
        ],
    )


def actual_chat_js_form() -> FlapiPage:
    """Form using raw HTML components and <form action="submit">"""
    # Create page
    args = get_request_context().args
    data = get_request_context().json.get("formData", {})
    chat_id = args.get(FlapiEnum.CHAT_ID, data.get(FlapiEnum.CHAT_ID))
    # username_extra returns the username from the proxy server.
    # Falls back to "anonymous" for non-Windows systems without proxy.
    current_user = get_request_context().username_extra or "anonymous"
    if not chat_id:
        raise RuntimeError("Missing chat id")
    logger.info(f"Accessing chat {chat_id} for {current_user}")
    # Verify that this user owns this chat
    with CHAT_LOCK:
        if chat_id not in USER_CHAT_MAP.get(current_user, []):
            raise RuntimeError("User does not own this chat")
        description = CHAT_INFO[chat_id]
    form = FormComponent(
        elements=[
            FormElement(
                name=FlapiEnum.QUESTION,
                label="",  # empty string means no label
                text_area_dim=(10, 80),
            ),
            FormElement(
                name=FlapiEnum.CHAT_ID,
                hidden_value=chat_id,
            ),
        ],
        js_save_function=prepare_route(MODULE_NAME, "chat_function"),
        js_history_function=prepare_route(
            MODULE_NAME, f"chat_function?history=True&chat_id={chat_id}"
        ),
        history_title="Question and Answer History",
        ctrl_enter_name=FlapiEnum.QUESTION,
        js_loading_text="Processing your question...",
        save_button_text="Ask",
        not_empty_fields=[FlapiEnum.QUESTION],
    )

    history_url = prepare_route(MODULE_NAME, "Fake_Chat")
    return FlapiPage(
        title="Actual Chat Page",
        objects=[
            HtmlComponent(
                html="""The purpose of this page is to show how to setup a
            interface for a AI chat bot.

            <p> Type a question and click save or hit
            <i>&lt;ctrl&gt;-&lt;enter&gt;</i>.<p>"""
            ),
            HtmlComponent(
                html=f'<p><a href="{history_url}">Back to chat list</a></p>'
            ),
            HtmlComponent(html=f"<p><p>Description: {description}</p>"),
            form,
        ],
    )


def chat_function() -> dict:
    """Handle chat submission."""
    args = get_request_context().args
    data = get_request_context().json.get("formData", {})
    logger.info(f"Chat data: {data=} {args=}")

    chat_id = args.get(FlapiEnum.CHAT_ID, data.get(FlapiEnum.CHAT_ID))
    if not chat_id:
        raise RuntimeError("Missing chat id")
    if "history" in args:
        # get chat history
        logger.info(f"Getting chat history for {chat_id}")
        formatted_history = ""
        with CHAT_LOCK:
            history = CHAT_HISTORY.get(chat_id, [])
        for entry in history:
            formatted_history += entry
        logger.info(
            f"returning chat history for {chat_id}\n{formatted_history=}"
        )
        return {
            FlapiEnum.STATUS: FlapiEnum.SUCCESS,
            FlapiEnum.FORMATTED_HISTORY: formatted_history,
        }
    # Respond to question
    if not (question := data.get(FlapiEnum.QUESTION)):
        raise RuntimeError("Missing question")
    response = ai_chat_emulator(chat_id, question)
    formatted_response = formatted_question_and_response_html(
        question, response
    )
    with CHAT_LOCK:
        CHAT_HISTORY.setdefault(chat_id, []).insert(0, formatted_response)
    logger.info(f"Chat data: {chat_id=} {question=} {response=}")
    ret_dict = {
        FlapiEnum.STATUS: FlapiEnum.SUCCESS,
        FlapiEnum.FORMATTED_RESPONSE: formatted_response,
    }
    logger.info(f"{ret_dict=}")
    return ret_dict


def ai_chat_emulator(chat_id: str, question: str) -> str:
    """This is the function that you want to write. Any database
    or other data persisting should happen here.

    This one is pretty silly and ignores the question
    and generates a sentence with 5-10 random words."""
    logger.info(f"Chat data: {chat_id=} {question=}")
    # Generate a random response with 5-10 words
    sleep(3)  # Simulate a delay for processing
    num_words = random.randint(5, 10)
    response_words = [random.choice(WORDS) for _ in range(num_words)]
    response = " ".join(response_words)

    # Capitalize first letter and add period at the end
    response = response[0].upper() + response[1:] + "."
    return response


def formatted_question_and_response_html(question: str, response: str) -> str:
    """Format question and response as HTML."""
    return f"""
    <div style="margin: 10px 0; padding: 10px; border: 1px solid #ccc;
                color: #333; background: #f9f9f9;">
        <p><strong>Q:</strong> {question}</p>
        <p><strong>A:</strong> {response}</p>
    </div>
    """
