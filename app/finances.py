# IMPORTS
import json
from pathlib import Path
import streamlit as st
import pandas as pd
from PIL import Image, ImageOps
from io import BytesIO
import altair as alt
import base64
from datetime import date



# PAGE SETUP
st.set_page_config(
    page_title="My Finances",
    layout="wide",
    initial_sidebar_state=200
)


# LOADING THE DATA FROM JSON FILE
ROOT_DIR = Path(__file__).resolve().parent.parent
finance_data_file_path = ROOT_DIR / "financesData" / "finances.json"

with open(finance_data_file_path, 'r') as finance_data_file:
    finance_data = json.load(finance_data_file)

def rewriteToJson():
    with open(finance_data_file_path, "w") as finance_data_file:
        json.dump(finance_data, finance_data_file, indent=4)

# BANK IMAGES
monzo_logo = ROOT_DIR / "assets" / "banks" / "monzo.png"
morrisons_logo = ROOT_DIR / "assets" / "banks" / "morrisons.png"
canada_logo = ROOT_DIR / "assets" / "banks" / "canada.png"
cahoot_logo = ROOT_DIR / "assets" / "banks" / "cahoot.png"
trading212_logo = ROOT_DIR / "assets" / "banks" / "trading212.png"
nationwide_logo = ROOT_DIR / "assets" / "banks" / "nationwide.png"
tescobank_logo = ROOT_DIR / "assets" / "banks" / "tescobank.png"
zopa_logo = ROOT_DIR / "assets" / "banks" / "zopa.png"
tsb_logo = ROOT_DIR / "assets" / "banks" / "tsb.png"
bmo_logo = ROOT_DIR / "assets" / "banks" / "bmo.png"
tangerine_logo = ROOT_DIR / "assets" / "banks" / "tangerine.png"

LOGO_SIZE = (110, 110)


@st.cache_data(show_spinner=False)
def fetch_and_crop(source, size, focus=(0.5, 0.5)):
    source_str = str(source)
    if source_str.startswith("data:image"):
        encoded = source_str.split(",", 1)[1]
        img = Image.open(BytesIO(base64.b64decode(encoded)))
    elif source_str.startswith(("http://", "https://")):
        import requests
        response = requests.get(source_str, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        response.raise_for_status()
        img = Image.open(BytesIO(response.content))
    else:
        img = Image.open(source_str)

    img = ImageOps.exif_transpose(img).convert("RGBA")
    return ImageOps.fit(img, size, Image.Resampling.LANCZOS, centering=focus)


def load_image(source, size, focus=(0.5, 0.5)):
    try:
        return fetch_and_crop(source, size, focus)
    except Exception as error:
        st.session_state.setdefault("image_errors", {})[str(source)] = repr(error)
        return Image.new("RGBA", size, (240, 242, 246, 255))


def save_and_go_back(account_name, draft_values):
    account_details = finance_data["accounts"].get(account_name)
    if account_details is not None:
        account_details.update(draft_values)
        rewriteToJson()

    st.session_state["selected_account"] = None

account_types = ["Current", "Savings", "Cash Isa", "Investment", "Credit", "Pension"]
account_status_options = ["Open", "Closed"]


SKIP_EDIT_FIELDS = {"account-type", "interest/year", "percent-used", "bank"}
NUMERIC_EDIT_FIELDS = {
    "account-value",
    "interest-rate",
    "interest-limit",
    "credit-limit",
    "percent-used",
    "account-increase",
    "amount-invested",
    "total-contributed",
}





def render_detail_field(field, value, widget_key):
    label = field.replace("-", " ").title()

    if field == "status":
        current = str(value or "Open").title()
        idx = account_status_options.index(current) if current in account_status_options else 0
        return st.selectbox(label, account_status_options, index=idx, key=widget_key)

    if "date" in field:
        default_date = pd.to_datetime(value).date() if value else None
        picked = st.date_input(label, value=default_date, format="DD/MM/YYYY", key=widget_key)
        return str(picked) if picked else ""

    if isinstance(value, (int, float)) or field in NUMERIC_EDIT_FIELDS:
        return st.number_input(label, value=float(value or 0.0), key=widget_key)

    return st.text_input(label, value=str(value or ""), key=widget_key)

# ACCOUNT TYPE TOTALS
current_value = 0
savings_value = 0
taxable_savings_interest_total = 0
cash_isas_value = 0
investments_value = 0
credits_value = 0
pensions_value = 0
portfolio_value = 0
portfolio_value_no_credit = 0

for account in finance_data["accounts"]:
    if (finance_data["accounts"][account]["account-type"]) == "pension":
        pensions_value += finance_data["accounts"][account]["account-value"]
    elif (finance_data["accounts"][account]["account-type"]) == "credit":
        credits_value += finance_data["accounts"][account]["account-value"]
    elif (finance_data["accounts"][account]["account-type"]) == "current":
        current_value += finance_data["accounts"][account]["account-value"]
    elif (finance_data["accounts"][account]["account-type"]) == "savings":
        savings_value += finance_data["accounts"][account]["account-value"]
        taxable_savings_interest_total += finance_data["accounts"][account]["interest/year"]
    elif (finance_data["accounts"][account]["account-type"]) == "cash-isa":
        cash_isas_value += finance_data["accounts"][account]["account-value"]
    elif (finance_data["accounts"][account]["account-type"]) == "investment":
        investments_value += finance_data["accounts"][account]["account-value"]


portfolio_value_no_credit += (current_value + savings_value + cash_isas_value + investments_value + pensions_value)

portfolio_value += (portfolio_value_no_credit - credits_value)



total_isa_contributions = 0
total_cash_isa_contributions = 0
total_s_n_s_isa_contribution = 0

isa_accounts = {}


for contribution in finance_data["isa-deposits"].values():
    if contribution["linked-account"] not in isa_accounts:
        isa_accounts[contribution["linked-account"]] = 0

for contribution in finance_data["isa-deposits"].values():
    if contribution["type"] == "Cash":
        total_cash_isa_contributions += contribution["amount"]
    elif contribution["type"] == "S&S":
        total_s_n_s_isa_contribution += contribution["amount"]

    total_isa_contributions += contribution["amount"]
    isa_accounts[contribution["linked-account"]] += contribution["amount"]


@st.dialog("ISA contribution")
def contribution_adder(linked_account, linked_account_type):
    st.write("#### New contribution for " + linked_account)

    new_id = int(finance_data["isa-deposit-recent-id"].replace("-",""))+1 
    temp = f"{new_id:09d}"
    new_formatted_id = f"{temp[:3]}-{temp[3:6]}-{temp[6:]}"

    contribute_date = st.date_input("Date")
    contribute_amount = st.number_input("Amount contributed")

    contribute_type = ""
    if linked_account_type == "cash-isa":
        contribute_type = "Cash"
    if linked_account_type == "investment":
        contribute_type = "S&S"

    if st.button("Save", type="primary"):

        finance_data["isa-deposit-recent-id"] = new_formatted_id

        finance_data["isa-deposits"][new_formatted_id] = {
            "date": str(contribute_date),
            "linked-account": linked_account,
            "type": contribute_type,
            "amount": contribute_amount
        }

        rewriteToJson()
        st.rerun()






# FUNCTIONS
@st.dialog("Add new account", width="medium")
def account_adder(create_account_type):
    locked_account_type = create_account_type
    new_account_data = {}

    for field in finance_data["account-type-fields"][locked_account_type]:
        if field == "account-type" or "date-closed" in field or "interest/year" in field:
            continue
        elif "date" in field:
            new_account_data[field] = str(
                st.date_input(field.replace("-", " ").title(), format="DD/MM/YYYY", key=f"add_{locked_account_type}_{field}")
            )
        elif "value" in field or "rate" in field or "limit" in field or "increase" in field or "invested" in field:
            new_account_data[field] = st.number_input(
                field.replace("-", " ").title(),
                key=f"add_{locked_account_type}_{field}",
            )
        elif "status" in field:
            new_account_data[field] = st.selectbox(
                field.replace("-", " ").title(),
                account_status_options,
                key=f"add_{locked_account_type}_{field}",
            )
        else:
            new_account_data[field] = st.text_input(
                field.replace("-", " ").title(),
                key=f"add_{locked_account_type}_{field}",
            )

    if st.button("Save Account", key=f"save_account_{locked_account_type}"):
        account_name = str(new_account_data.pop("account-name", "")).strip()
        if not account_name:
            st.error("Please enter an account name.")
            return

        new_account_data.setdefault("date-closed", "2030-12-12")

        if locked_account_type in {"savings", "cash-isa"}:
            val = float(new_account_data.get("account-value", 0.0) or 0.0)
            rate = float(new_account_data.get("interest-rate", 0.0) or 0.0)
            new_account_data["interest/year"] = val * (rate / 100)

        new_account_data["account-type"] = locked_account_type
        finance_data["accounts"][account_name] = new_account_data
        rewriteToJson()

        st.session_state["last_created_account"] = new_account_data
        st.session_state.pop("active_add_account_type", None)
        st.session_state["show_account_added_toast"] = True
        st.rerun()


def update_snapshot():
    finance_data["snapshot"]["current-value"] = current_value
    finance_data["snapshot"]["savings-value"] = savings_value
    finance_data["snapshot"]["cash-isa-value"] = cash_isas_value
    finance_data["snapshot"]["investment-value"] = investments_value
    finance_data["snapshot"]["pension-value"] = pensions_value
    finance_data["snapshot"]["credits-value"] = credits_value
    finance_data["portfolio-value-history"]["date"].append(str(date.today()))
    finance_data["portfolio-value-history"]["net-worth"].append(portfolio_value)
    rewriteToJson()
    st.rerun()


def show_account_detail(account_name):
    account_details = finance_data["accounts"][account_name]
    acct_type = account_details.get("account-type", "current")
    expected_fields = finance_data.get("account-type-fields", {}).get(acct_type, list(account_details.keys()))

    # if st.button("Back & Save", icon=":material/arrow_back:"):
    #     st.session_state["selected_account"] = None
    #     st.rerun()

    # with st.container(horizontal=True):
    #     with st.container(horizontal=True):
    #         logo_path = globals().get(f"{account_details['bank'].lower()}_logo")
    #         if logo_path:
    #             st.image(load_image(logo_path, LOGO_SIZE))
    #         with st.container():
    #             st.write("### " + account_name)
    #             st.write("##### " + account_details["bank"])
    #     if account_details["status"] == "Open":
    #         st.badge(
    #             label=account_details["status"],
    #             color="green"
    #             )
    #     else:
    #         st.badge(
    #             label=account_details["status"],
    #             color="red"
    #             )

    # with st.container(horizontal=True):
    #     st.metric(
    #         label="Account value",
    #         value=f"£{account_details["account-value"]:,.2f}",
    #         border=True
    #     )
    #     if account_details["account-type"] == "savings" or account_details["account-type"] == "cash-isa":
    #         st.metric(
    #             label="Interest rate",
    #             value=f"{account_details["interest-rate"]:,.2f}%",
    #             border=True
    #         )
    #         st.metric(
    #             label="Interest per year",
    #             value=f"£{account_details["interest/year"]:,.2f}",
    #             border=True
    #         )
    #         if account_details["account-type"] == "savings":
    #             st.metric(
    #                 label="Interest limit",
    #                 value=f"£{account_details["interest-limit"]:,.2f}",
    #                 border=True
    #             )
    #     elif account_details["account-type"] == "investment":
    #         st.metric(
    #             label="Amount deposited",
    #             value=f"£{account_details["amount-invested"]:,.2f}",
    #             border=True
    #         )
    #         st.metric(
    #             label="Percentage increase",
    #             value=f"{((account_details["account-value"]/account_details["amount-invested"])-1)*100:,.2f}%",
    #             border=True
    #         )
    #     elif account_details["account-type"] == "credit":
    #         st.metric(
    #             label="Credit limit",
    #             value=f"£{account_details["credit-limit"]:,.2f}",
    #             border=True
    #         )
    #         st.metric(
    #             label="Credit used",
    #             value=f"{account_details["account-value"]/account_details["credit-limit"]*100:,.1f}%",
    #             border=True
    #         )
    #     elif account_details["account-type"] == "pension":
    #         st.metric(
    #             label="Amount contributed",
    #             value=f"£{account_details["total-contributed"]:,.2f}",
    #             border=True
    #         )
    #         st.metric(
    #             label="Percentage increase",
    #             value=f"{((account_details["account-value"]/account_details["total-contributed"])-1)*100:,.0f}%",
    #             border=True
    #         )    

    # st.write(account_details)

    # Build editable values from schema + current account_details
    draft_values = {}
    new_account_name = account_name
    col1_fields = {"bank", "status", "date-opened", "date-closed"}
    excluded_from_cols = col1_fields | {"account-name", "notes"} | SKIP_EDIT_FIELDS

    # Top bar & Back & Save button
    st.button(
            "Back & Save",
            icon=":material/arrow_back:",
            on_click=save_and_go_back,
            kwargs={
                "account_name": account_name,
                "draft_values": st.session_state.get(f"draft_{account_name}", {}),
            },
        )

    with st.container(horizontal=True):
        with st.container(horizontal=True):
            logo_path = globals().get(f"{account_details['bank'].lower()}_logo")
            if logo_path:
                st.image(load_image(logo_path, LOGO_SIZE))
            with st.container():
                st.write("### " + new_account_name)
                st.write("##### " + account_details["bank"])
        if account_details["status"] == "Open":
            st.badge(
                label=account_details["status"],
                color="green",
            )
        else:
            st.badge(
                label=account_details["status"],
                color="red",
            )

    with st.container(horizontal=True):
        st.metric(
            label="Account value",
            value=f"£{account_details['account-value']:,.2f}",
            border=True,
        )
        if account_details["account-type"] == "savings" or account_details["account-type"] == "cash-isa":
            st.metric(
                label="Interest rate",
                value=f"{account_details['interest-rate']:,.2f}%",
                border=True,
            )
            st.metric(
                label="Interest per year",
                value=f"£{account_details['interest/year']:,.2f}",
                border=True,
            )
            if account_details["account-type"] == "savings":
                st.metric(
                    label="Interest limit",
                    value=f"£{account_details['interest-limit']:,.2f}",
                    border=True,
                )
        elif account_details["account-type"] == "investment":
            st.metric(
                label="Amount deposited",
                value=f"£{account_details['amount-invested']:,.2f}",
                border=True,
            )
            st.metric(
                label="Percentage increase",
                value=f"{((account_details['account-value']/account_details['amount-invested'])-1)*100:,.2f}%" if account_details.get("amount-invested") else "0.00%",
                border=True,
            )
        elif account_details["account-type"] == "credit":
            st.metric(
                label="Credit limit",
                value=f"£{account_details['credit-limit']:,.2f}",
                border=True,
            )
            st.metric(
                label="Credit used",
                value=f"{(account_details['account-value']/account_details['credit-limit']*100):,.1f}%" if account_details.get("credit-limit") else "0.0%",
                border=True,
            )
        elif account_details["account-type"] == "pension":
            st.metric(
                label="Amount contributed",
                value=f"£{account_details['total-contributed']:,.2f}",
                border=True,
            )
            st.metric(
                label="Percentage increase",
                value=f"{((account_details['account-value']/account_details['total-contributed'])-1)*100:,.0f}%" if account_details.get("total-contributed") else "0%",
                border=True,
            )


    # Render editable details before header/metrics so edits update live on rerun
    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.write("##### Account details")

            # Render status first so date-closed knows the current status
            if "status" in expected_fields:
                draft_values["status"] = render_detail_field(
                    field="status",
                    value=account_details.get("status"),
                    widget_key=f"edit_{account_name}_status",
                )

            current_status = draft_values.get("status", account_details.get("status", "Open"))
            new_type_label = st.selectbox(
                "Account Type",
                account_types,
                index=account_types.index(acct_type.replace("-", " ").title())
                if acct_type.replace("-", " ").title() in account_types
                else 0,
                key=f"edit_{account_name}_account_type",
            )
            draft_values["account-type"] = new_type_label.lower().replace(" ", "-")

            if "date-opened" in expected_fields:
                draft_values["date-opened"] = render_detail_field(
                    field="date-opened",
                    value=account_details.get("date-opened"),
                    widget_key=f"edit_{account_name}_date-opened",
                )

            if "date-closed" in expected_fields and current_status == "Closed":
                draft_values["date-closed"] = render_detail_field(
                    field="date-closed",
                    value=account_details.get("date-closed"),
                    widget_key=f"edit_{account_name}_date-closed",
                )

    with col2:
        with st.container(border=True):
            st.write("##### Balances & Rates")
            for field in expected_fields:
                if field in excluded_from_cols:
                    continue
                draft_values[field] = render_detail_field(
                    field=field,
                    value=account_details.get(field),
                    widget_key=f"edit_{account_name}_{field}",
                )

    if account_details['account-type'] == "investment" or account_details['account-type'] == "cash-isa":
        with st.container(border=True):
            with st.container(horizontal=True, horizontal_alignment="distribute"):
                st.write("##### ISA contributions")
                if st.button(
                    label="Add contribution",
                    type="primary",
                    icon=":material/add:"
                ):
                    contribution_adder(account_name, account_details['account-type'])

            isa_contribution_data = {
                "Date (YYYY-MM-DD)" : [],
                "Amount" : []
            }

            for contribution in finance_data["isa-deposits"].values():
                if contribution["linked-account"] == account_name:
                    isa_contribution_data["Date (YYYY-MM-DD)"].append(contribution["date"])
                    isa_contribution_data["Amount"].append(f"£{int(contribution["amount"]):,.2f}")

            st.table(isa_contribution_data, border="horizontal")

    # Full-width Notes text area underneath both columns
    if "notes" in expected_fields or "notes" in account_details:
        with st.container(border=True):
            draft_values["notes"] = st.text_area(
                "Notes",
                value=str(account_details.get("notes") or ""),
                key=f"edit_{account_name}_notes",
            )

    # Recompute derived fields from edited values
    if acct_type in {"savings", "cash-isa"} and "account-value" in draft_values and "interest-rate" in draft_values:
        draft_values["interest/year"] = draft_values["account-value"] * (draft_values["interest-rate"] / 100)

    if acct_type == "credit" and "account-value" in draft_values and "credit-limit" in draft_values:
        limit = draft_values["credit-limit"]
        draft_values["percent-used"] = (draft_values["account-value"] / limit * 100) if limit else 0.0

    # Sync draft changes into account_details for live display above
    account_details.update(draft_values)


selected_account = st.session_state.get("selected_account")
if selected_account in finance_data["accounts"]:
    show_account_detail(selected_account)
    st.stop()

if st.session_state.pop("show_account_added_toast", False):
    st.toast(
        body="Account successfully added!",
        icon=":material/celebration:",
    )

with st.container(horizontal=True, horizontal_alignment="distribute"):
    st.title("Portfolio overview")
    st.button(
        label="Take snapshot", 
        icon=":material/add_a_photo:", 
        type="primary",
        on_click=update_snapshot
        )
    add_account = st.menu_button("Add new account", icon=":material/add:", options=["Current", "Savings", "Cash ISA", "Investment", "Credit", "Pension"], type="primary")
    if add_account == "Current":
        account_adder("current")
    if add_account == "Savings":
        account_adder("savings")
    if add_account == "Cash ISA":
        account_adder("cash-isa")
    if add_account == "Investment":
        account_adder("investment")
    if add_account == "Credit":
        account_adder("credit")
    if add_account == "Pension":
        account_adder("pension")






previous_snapshot_current_value = finance_data["snapshot"]["current-value"]
previous_snapshot_savings_value = finance_data["snapshot"]["savings-value"]
previous_snapshot_cash_isas_value = finance_data["snapshot"]["cash-isa-value"]
previous_snapshot_investments_value = finance_data["snapshot"]["investment-value"]
previous_snapshot_credits_value = finance_data["snapshot"]["credits-value"]
previous_snapshot_pensions_value = finance_data["snapshot"]["pension-value"]
previous_snapshot_portfolio_value = ((previous_snapshot_current_value + previous_snapshot_savings_value + previous_snapshot_cash_isas_value + previous_snapshot_investments_value + previous_snapshot_pensions_value) - previous_snapshot_credits_value)







# st.write(new_account_data)

# SNAPSHOT MAIN STAT VIEW
col1, col2, col3 = st.columns(3)
col1.metric(
    label="Net worth", 
    value=f"£{portfolio_value:,.2f}", 
    delta=portfolio_value - previous_snapshot_portfolio_value,
    format="£%,.2f", 
    border=True, 
    height="stretch"
    )
col2.metric(
    label="Instantly available", 
    value=f"£{(current_value + savings_value) - credits_value:,.2f}",
    delta="(current + savings) - credits", 
    delta_color="off", 
    delta_arrow="off", 
    border=True, 
    height="stretch"
    )
col3.metric(
    label="Taxable interest from savings / year", 
    value=f"£{taxable_savings_interest_total:,.2f}",
    delta="! KEEP BELOW £1000 !", 
    delta_color="red", 
    delta_arrow="off", 
    border=True, 
    height="stretch"
    )

# ALL ACCOUNT TYPE OVER VIEW
col1, col2, col3, col4, col5, col6 = st.columns(6)
col1.metric(
    label="Current", 
    value=f"£{current_value:,.2f}", 
    delta=current_value - previous_snapshot_current_value,
    format="£%,.2f",
    border=True
    )
col2.metric(
    label="Savings", 
    value=f"£{savings_value:,.2f}",
    delta=savings_value - previous_snapshot_savings_value, 
    format="£%,.2f",
    border=True
    )
col3.metric(
    label="Cash ISAs", 
    value=f"£{cash_isas_value:,.2f}", 
    delta=cash_isas_value - previous_snapshot_cash_isas_value, 
    format="£%,.2f",
    border=True
    )
col4.metric(
    label="Investments",
    value=f"£{investments_value:,.2f}",
    delta=investments_value - previous_snapshot_investments_value, 
    format="£%,.2f",
    border=True
    )
col5.metric(
    label="Credit owed", 
    value=f"£{credits_value:,.2f}",
    delta=credits_value - previous_snapshot_credits_value, 
    format="£%,.2f",
    border=True
    )
col6.metric(
    label="Pensions", 
    value=f"£{pensions_value:,.2f}",
    delta=pensions_value - previous_snapshot_pensions_value, 
    format="£%,.2f",
    border=True
    )


with st.container(horizontal=True, horizontal_alignment="distribute"):
    with st.container(border=True):
        st.write("##### " + "Net worth history")

        df = pd.DataFrame(finance_data["portfolio-value-history"])

        chart = (
            alt.Chart(df)
            .mark_line()
            .encode(
                x=alt.X(
                    "date:N",
                    title="Date (YYYY-MM-DD)",
                    axis=alt.Axis(labelAngle=-45),
                ),
                y=alt.Y(
                    "net-worth:Q",
                    title="Net worth (£)",
                    scale=alt.Scale(zero=False),
                ),
            )
            .properties(height=260)
        )

        st.altair_chart(chart, use_container_width=True)

    with st.container(border=True, height="stretch"):
        st.write("##### " + "Allocation")
        st.progress(current_value/portfolio_value_no_credit, text=f"Current - {(current_value/portfolio_value_no_credit)*100:,.0f}%")
        st.progress(savings_value/portfolio_value_no_credit, text=f"Savings - {(savings_value/portfolio_value_no_credit)*100:,.0f}%")
        st.progress(cash_isas_value/portfolio_value_no_credit, text=f"Cash ISA - {(cash_isas_value/portfolio_value_no_credit)*100:,.0f}%")
        st.progress(investments_value/portfolio_value_no_credit, text=f"Investments - {(investments_value/portfolio_value_no_credit)*100:,.0f}%")
        st.progress(pensions_value/portfolio_value_no_credit, text=f"Pensions - {(pensions_value/portfolio_value_no_credit)*100:,.0f}%")







with st.container(horizontal=True, horizontal_alignment="distribute"):
    with st.container(border=True, height="stretch"):
            st.write("##### " + "ISA allowance")
            st.progress(
                value=total_isa_contributions/20000, 
                text=f"£{total_isa_contributions:,.2f} out of £20,000 used this year")
            st.text(f"Cash - £{total_cash_isa_contributions:,.2f}, S&S - £{total_s_n_s_isa_contribution:,.2f}")
    with st.container(border=True):
        st.write("##### " + "Credit utilisation")

        total_used = 0
        total_limit = 0

        for account in finance_data["accounts"]:
            if finance_data["accounts"][account]["account-type"] == "credit":
                used = finance_data["accounts"][account]["account-value"]
                total_used += used
                limit = finance_data["accounts"][account]["credit-limit"]
                total_limit += limit
                percentage = used / limit
                st.progress(percentage, text=f"{finance_data["accounts"][account]["bank"]} {account} - £{used:,.2f} of £{limit:,.0f}")


        total_percentage = total_used/total_limit

        st.progress(
            value=total_percentage,
            text=f"OVERALL USAGE - {total_percentage*100:,.0f}%",
        )


current, savings, cash_isas, investments, pensions, credit, all = st.tabs(["Current", "Savings", "Cash ISAs", "Investments", "Pensions", "Credit", "All"])

with current:
    with st.container():
        h1, h2, h3, h4 = st.columns([1, 2, 1, 1], vertical_alignment="center")
        h1.markdown("<u>**Bank**</u> ", unsafe_allow_html=True)
        h2.markdown("<u>**Account**</u> ", unsafe_allow_html=True)
        h3.markdown("<u>**Account value**</u> ", unsafe_allow_html=True)
        h4.markdown("")

        for account, details in finance_data["accounts"].items():
            if details["account-type"] == "current" and details["status"] == "Open":
                c1, c2, c3, c4 = st.columns([1, 2, 1, 1], vertical_alignment="center")
                c1.write(details['bank'])
                c2.write(account)
                c3.write(f"£{details['account-value']:,.2f}")
                if c4.button("View more", key=f"{account}_view_more", icon=":material/arrow_outward:"):
                    st.session_state["selected_account"] = account
                    st.rerun()
with savings:
    with st.container():
        h1, h2, h3, h4, h5 = st.columns([1, 2, 1, 1, 1], vertical_alignment="center")
        h1.markdown("<u>**Bank**</u> ", unsafe_allow_html=True)
        h2.markdown("<u>**Account**</u> ", unsafe_allow_html=True)
        h3.markdown("<u>**Account value**</u> ", unsafe_allow_html=True)
        h4.markdown("<u>**Interest rate**</u> ", unsafe_allow_html=True)
        h5.markdown("")

        for account, details in finance_data["accounts"].items():
            if details["account-type"] == "savings" and details["status"] == "Open":
                c1, c2, c3, c4, c5 = st.columns([1, 2, 1, 1, 1], vertical_alignment="center")
                c1.write(details['bank'])
                c2.write(account)
                c3.write(f"£{details['account-value']:,.2f}")
                c4.write(f"{int(details['interest-rate']):,.2f}%")
                if c5.button("View more", key=f"{account}_view_more", icon=":material/arrow_outward:"):
                    st.session_state["selected_account"] = account
                    st.rerun()
with cash_isas:
    with st.container():
        h1, h2, h3, h4 = st.columns([2, 1, 1, 1], vertical_alignment="center")
        h1.markdown("<u>**Bank**</u> ", unsafe_allow_html=True)
        h2.markdown("<u>**Account value**</u> ", unsafe_allow_html=True)
        h3.markdown("<u>**Interest rate**</u> ", unsafe_allow_html=True)
        h4.markdown("")

        for account, details in finance_data["accounts"].items():
            if details["account-type"] == "cash-isa" and details["status"] == "Open":
                c1, c2, c3, c4 = st.columns([2, 1, 1, 1], vertical_alignment="center")
                c1.write(details['bank'])
                c2.write(f"£{details['account-value']:,.2f}")
                c3.write(f"{int(details['interest-rate']):,.2f}%")
                if c4.button("View more", key=f"{account}_view_more", icon=":material/arrow_outward:"):
                    st.session_state["selected_account"] = account
                    st.rerun()
with investments:
    with st.container():
        h1, h2, h3 = st.columns([2, 1, 1], vertical_alignment="center")
        h1.markdown("<u>**Account name**</u> ", unsafe_allow_html=True)
        h2.markdown("<u>**Account value**</u> ", unsafe_allow_html=True)
        h3.markdown("")

        for account, details in finance_data["accounts"].items():
            if details["account-type"] == "investment" and details["status"] == "Open":
                c1, c2, c3 = st.columns([2, 1, 1], vertical_alignment="center")
                c1.write(account)
                c2.write(f"£{details['account-value']:,.2f}")
                if c3.button("View more", key=f"{account}_view_more", icon=":material/arrow_outward:"):
                    st.session_state["selected_account"] = account
                    st.rerun()

with credit:
    with st.container():
        h1, h2, h3, h4, h5 = st.columns([1, 2, 1, 1, 1], vertical_alignment="center")
        h1.markdown("<u>**Bank**</u> ", unsafe_allow_html=True)
        h2.markdown("<u>**Account**</u> ", unsafe_allow_html=True)
        h3.markdown("<u>**Amount owed**</u> ", unsafe_allow_html=True)
        h4.markdown("<u>**Percentage used**</u> ", unsafe_allow_html=True)
        h5.markdown("")

        for account, details in finance_data["accounts"].items():
            if details["account-type"] == "credit" and details["status"] == "Open":
                c1, c2, c3, c4, c5 = st.columns([1, 2, 1, 1, 1], vertical_alignment="center")
                c1.write(details['bank'])
                c2.write(account)
                c3.write(f"£{details['account-value']:,.2f}")
                credit_limit = float(details.get("credit-limit") or 0)
                if credit_limit > 0:
                    pct_used = (float(details.get("account-value") or 0) / credit_limit) * 100
                else:
                    pct_used = float(details.get("percent-used") or 0)

                c4.write(f"{pct_used:,.0f}%")
                if c5.button("View more", key=f"{account}_view_more", icon=":material/arrow_outward:"):
                    st.session_state["selected_account"] = account
                    st.rerun()
                    
with pensions:
    with st.container():
        h1, h2, h3 = st.columns([3, 2, 1.5], vertical_alignment="center")
        h1.markdown("<u>**Pension scheme**</u> ", unsafe_allow_html=True)
        h2.markdown("<u>**Current value**</u> ", unsafe_allow_html=True)
        h3.markdown("")

        for account, details in finance_data["accounts"].items():
            if details["account-type"] == "pension" and details["status"] == "Open":
                c1, c2, c3 = st.columns([3, 2, 1.5], vertical_alignment="center")
                c1.write(account)
                c2.write(f"£{details['account-value']:,.2f}")
                
                # type="tertiary" renders as borderless clickable text
                if c3.button("View more", key=f"{account}_view_more", icon=":material/arrow_outward:"):
                    st.session_state["selected_account"] = account
                    st.rerun()

with all:
    with st.container():
        account_search = st.text_input(
                label="Search for...",
                label_visibility="collapsed",
                placeholder="Search by bank...",
                icon=":material/search:",
                width="stretch",
                key="all_tab_bank_search",
            )

        clean_query = (account_search or "").strip().casefold()

        filtered_accounts = [
            (account, details)
            for account, details in finance_data["accounts"].items()
            if not clean_query or clean_query in str(details.get("bank", "")).casefold()
        ]



        h1, h2, h3, h4 = st.columns([1, 2, 1, 1], vertical_alignment="center")
        h1.markdown("<u>**Bank**</u> ", unsafe_allow_html=True)
        h2.markdown("<u>**Account name**</u> ", unsafe_allow_html=True)
        h3.markdown("<u>**Account status**</u> ", unsafe_allow_html=True)
        h4.markdown("")

        if filtered_accounts:
            for account, details in filtered_accounts:
                c1, c2, c3, c4 = st.columns([1, 2, 1, 1], vertical_alignment="center")
                c1.write(details['bank'])
                c2.write(account)
                c3.write(details['status'])
                if c4.button("View more", key=f"{account}_view_more_all", icon=":material/arrow_outward:"):
                    st.session_state["selected_account"] = account
                    st.rerun()
        else:
            st.caption("No accounts match that bank name.")