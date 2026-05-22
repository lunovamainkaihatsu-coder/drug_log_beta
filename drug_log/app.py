import streamlit as st
import json
from pathlib import Path
from datetime import date

APP_TITLE = "おくすりメイト β"
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

ITEMS_FILE = DATA_DIR / "items.json"
LOG_FILE = DATA_DIR / "daily_log.json"

DEFAULT_TIMINGS = ["朝", "昼", "夜", "寝る前"]


def load_json(path, default):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default
    return default


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_items():
    return load_json(ITEMS_FILE, [])


def save_items(items):
    save_json(ITEMS_FILE, items)


def load_log():
    return load_json(LOG_FILE, {})


def save_log(log):
    save_json(LOG_FILE, log)


def today_key():
    return str(date.today())


def make_item_id(items):
    if not items:
        return 1
    return max(item["id"] for item in items) + 1


st.set_page_config(
    page_title=APP_TITLE,
    page_icon="💊",
    layout="wide"
)

st.markdown(
    """
    <style>
    .main {
        background: #fffaf7;
    }
    .title-box {
        background: linear-gradient(135deg, #fff0f3, #f0f7ff);
        padding: 24px;
        border-radius: 24px;
        box-shadow: 0 4px 14px rgba(0,0,0,0.06);
        margin-bottom: 20px;
    }
    .small-note {
        color: #777;
        font-size: 14px;
    }
    </style>
    """,
    unsafe_allow_html=True
)

st.markdown(
    f"""
    <div class="title-box">
        <h1>💊 {APP_TITLE}</h1>
        <p>薬とサプリを分けて、今日飲んだかをやさしく管理するアプリです。</p>
        <p class="small-note">※服用方法の変更は必ず医師・薬剤師に確認してください。</p>
    </div>
    """,
    unsafe_allow_html=True
)

items = load_items()
daily_log = load_log()
today = today_key()

if today not in daily_log:
    daily_log[today] = {}

page = st.sidebar.radio(
    "メニュー",
    ["今日のチェック", "登録する", "一覧・編集", "記録を見る"]
)

# =========================
# 今日のチェック
# =========================
if page == "今日のチェック":

    st.header("📅 今日のチェック")

    st.info(
        "β版です。服用内容・量・タイミングの変更は医師・薬剤師へ相談してください。"
    )

    if not items:
        st.info("まだ登録がありません。")
    else:

        st.markdown("### 🔔 今日まだ飲んでないもの")

        unchecked_items = []

        for item in items:
            item_key = str(item["id"])

            if not daily_log[today].get(item_key, False):
                unchecked_items.append(item)

        if unchecked_items:
            for item in unchecked_items:
                st.write(
                    f"⬜ {item['category']}｜"
                    f"{item['name']}｜"
                    f"{item['timing']}｜"
                    f"{item['amount']}"
                )
        else:
            st.success("今日の分は全部チェック済み！")

        st.markdown("---")

        total = len(items)
        done = 0

        for item in items:

            item_key = str(item["id"])

            checked = st.checkbox(
                f"{item['category']}｜"
                f"{item['name']}｜"
                f"{item['timing']}｜"
                f"{item['amount']}",
                value=daily_log[today].get(item_key, False),
                key=f"today_{item_key}"
            )

            daily_log[today][item_key] = checked

            if checked:
                done += 1

        st.progress(done / total if total else 0)

        st.write(f"達成率：{done}/{total}")

        st.markdown("---")

        st.subheader("📝 今日の体調メモ")

        if "memo" not in daily_log[today]:
            daily_log[today]["memo"] = ""

        daily_log[today]["memo"] = st.text_area(
            "自由メモ",
            value=daily_log[today]["memo"],
            placeholder="例：少し眠い、体調普通、集中できた"
        )

        save_log(daily_log)
# =========================
# 登録する
# =========================
elif page == "登録する":
    st.header("➕ 新しく登録する")

    with st.form("add_item_form"):
        category = st.radio("分類", ["薬", "サプリ"], horizontal=True)

        name = st.text_input("名前", placeholder="例：ビタミンD、亜鉛、処方薬など")

        timing_choice = st.selectbox(
            "いつ飲む？",
            DEFAULT_TIMINGS + ["自分で入力する"]
        )

        if timing_choice == "自分で入力する":
            timing = st.text_input("飲むタイミング", placeholder="例：食後、運動前、必要な時")
        else:
            timing = timing_choice

        amount = st.text_input("何錠・どのくらい？", placeholder="例：1錠、2粒、1包、10ml")

        effect = st.text_input("効果・目的（任意）", placeholder="例：睡眠、集中、筋トレ、体調管理")

        st.markdown("### 自分で項目を追加")
        custom_keys = st.text_area(
            "追加したい項目名を1行ずつ入力",
            placeholder="例：\n食前/食後\n注意点\n買った場所\n残量"
        )

        submitted = st.form_submit_button("登録する")

        if submitted:
            if not name:
                st.error("名前は入力してね。")
            elif not timing:
                st.error("飲むタイミングを入力してね。")
            elif not amount:
                st.error("量を入力してね。")
            else:
                custom_fields = {}

                for key in custom_keys.splitlines():
                    key = key.strip()
                    if key:
                        custom_fields[key] = ""

                new_item = {
                    "id": make_item_id(items),
                    "category": category,
                    "name": name,
                    "timing": timing,
                    "amount": amount,
                    "effect": effect,
                    "custom_fields": custom_fields
                }

                items.append(new_item)
                save_items(items)
                st.success(f"{name} を登録したよ！")

# =========================
# 一覧・編集
# =========================
elif page == "一覧・編集":
    st.header("📋 登録一覧・編集")

    if not items:
        st.info("まだ登録がありません。")
    else:
        for item in items:
            with st.expander(f"{item['category']}｜{item['name']}"):
                with st.form(f"edit_form_{item['id']}"):
                    category = st.radio(
                        "分類",
                        ["薬", "サプリ"],
                        index=0 if item["category"] == "薬" else 1,
                        horizontal=True,
                        key=f"cat_{item['id']}"
                    )

                    name = st.text_input("名前", value=item["name"], key=f"name_{item['id']}")
                    timing = st.text_input("いつ", value=item["timing"], key=f"timing_{item['id']}")
                    amount = st.text_input("何錠・量", value=item["amount"], key=f"amount_{item['id']}")
                    effect = st.text_input("効果・目的", value=item.get("effect", ""), key=f"effect_{item['id']}")

                    st.markdown("#### カスタム項目")

                    custom_fields = item.get("custom_fields", {})

                    updated_custom_fields = {}
                    for key, value in custom_fields.items():
                        updated_custom_fields[key] = st.text_input(
                            key,
                            value=value,
                            key=f"custom_{item['id']}_{key}"
                        )

                    new_custom_key = st.text_input(
                        "新しい項目を追加",
                        placeholder="例：注意点",
                        key=f"new_custom_{item['id']}"
                    )

                    col1, col2 = st.columns(2)

                    with col1:
                        update_btn = st.form_submit_button("更新する")

                    with col2:
                        delete_btn = st.form_submit_button("削除する")

                    if update_btn:
                        item["category"] = category
                        item["name"] = name
                        item["timing"] = timing
                        item["amount"] = amount
                        item["effect"] = effect

                        if new_custom_key:
                            updated_custom_fields[new_custom_key] = ""

                        item["custom_fields"] = updated_custom_fields

                        save_items(items)
                        st.success("更新したよ！")
                        st.rerun()

                    if delete_btn:
                        items = [x for x in items if x["id"] != item["id"]]
                        save_items(items)
                        st.warning("削除したよ。")
                        st.rerun()

# =========================
# 記録を見る
# =========================
elif page == "記録を見る":
    st.header("📖 記録を見る")

    if not daily_log:
        st.info("まだ記録がありません。")
    else:
        selected_date = st.selectbox(
            "日付を選ぶ",
            sorted(daily_log.keys(), reverse=True)
        )

        logs = daily_log.get(selected_date, {})

        st.subheader(f"{selected_date} の記録")

        if not logs:
            st.info("この日の記録はありません。")
        else:
            id_to_item = {str(item["id"]): item for item in items}

            for item_id, checked in logs.items():
                item = id_to_item.get(item_id)

                if item:
                    mark = "✅" if checked else "⬜"
                    st.write(f"{mark} {item['category']}｜{item['name']}｜{item['timing']}｜{item['amount']}")
                else:
                    mark = "✅" if checked else "⬜"
                    st.write(f"{mark} 削除済みの項目 ID:{item_id}")
