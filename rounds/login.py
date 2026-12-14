"""Sign-in screen: join a class, open the instructor desk, or practise alone."""
import streamlit as st

from rounds import classroom as CR


def render(s):
    st.title("ESG Decision Desk")
    st.markdown("Learn decision-tree regression by predicting a rating provider's ESG score from "
                "**fictional** BRSR Core disclosures, then shortlisting companies for an ESG fund.")
    st.caption("No accounts or passwords are stored. Classes live in the app's memory and end when the app restarts.")
    student, instructor, solo = st.tabs(["Student", "Instructor", "Practise alone"])
    with student:
        with st.form("join"):
            code = st.text_input("Class code", max_chars=6, key="login_code",
                                 help="Six letters and digits, from your instructor")
            name = st.text_input("Your name or team", max_chars=40, key="login_name")
            if st.form_submit_button("Join class", type="primary"):
                try:
                    code = CR.join(code, name)
                except ValueError as e:
                    st.error(str(e))
                else:
                    s.role, s.class_code, s.student = "student", code, name.strip()
                    s.decisions["name"] = name.strip()
                    st.rerun()
    with instructor:
        with st.form("instr_login"):
            pw = st.text_input("Instructor passcode", type="password", key="login_pw")
            if st.form_submit_button("Open the instructor desk", type="primary"):
                if pw == CR.instructor_code():
                    s.role = "instructor"
                    st.rerun()
                else:
                    st.error("That passcode is not right.")
    with solo:
        st.markdown("Work through all six rounds on your own. No instructor, no shocks.")
        if st.button("Start practising", key="login_solo"):
            s.role = "solo"
            st.rerun()
