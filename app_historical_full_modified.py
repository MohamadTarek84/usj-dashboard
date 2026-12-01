def render_q14_workshops_positive_summary(original_data, coded_filter_data):
    """Q14 overview: participation status and usefulness, shown as side-by-side clustered charts."""
    workshops = [
        ("14_a-", "Recherche d’emploi"),
        ("14_b-", "Compétences en entretien"),
        ("14_c-", "Compétences en communication"),
        ("14_d-", "Compétences en présentation"),
        ("14_e-", "Compétences en leadership"),
        ("14_f-", "Connaissance de soi / prise de décision de carrière"),
        ("14_g-", "Démarrer votre propre entreprise"),
        ("14_h-", "Créer et gérer une persona publique sur les réseaux sociaux"),
        ("14_i-", "Créer votre propre blog"),
    ]
    participant_options = {"tout a fait", "plutot oui", "plutot non", "pas du tout"}
    expected_options = participant_options | {"pas participe", "pas au courant"}
    rows = []
    for prefix, label in workshops:
        col = find_column_by_prefix(original_data.columns, [prefix])
        if col is None:
            continue
        responses, _, _, _ = get_applicable_response_series(original_data, coded_filter_data, col)
        norm = responses.dropna().map(normalize_response_for_order)
        norm = norm[norm.isin(expected_options)]
        total_n = int(len(norm))
        if total_n == 0:
            continue
        participated_n = int(norm.isin(participant_options).sum())
        pas_participe_n = int(norm.eq("pas participe").sum())
        pas_au_courant_n = int(norm.eq("pas au courant").sum())
        participants = norm[norm.isin(participant_options)]
        participant_n = int(len(participants))
        utile_n = int(participants.isin({"tout a fait", "plutot oui"}).sum())
        pas_utile_n = int(participants.isin({"plutot non", "pas du tout"}).sum())
        rows.append({
            "Workshop": label,
            "A participé (%)": participated_n / total_n * 100,
            "Pas participé (%)": pas_participe_n / total_n * 100,
            "Pas au courant (%)": pas_au_courant_n / total_n * 100,
            "Utile (%)": utile_n / participant_n * 100 if participant_n else 0.0,
            "Pas utile (%)": pas_utile_n / participant_n * 100 if participant_n else 0.0,
            "N total": total_n,
            "N participants": participated_n,
            "N pas participé": pas_participe_n,
            "N pas au courant": pas_au_courant_n,
            "N utile": utile_n,
            "N pas utile": pas_utile_n,
        })
    summary = pd.DataFrame(rows)
    if summary.empty:
        st.warning("Aucune donnée exploitable n’a été détectée pour les workshops de la question 14.")
        return
    summary["Workshop"] = pd.Categorical(summary["Workshop"], categories=[x[1] for x in workshops], ordered=True)
    summary = summary.sort_values("Workshop", ascending=False).reset_index(drop=True)

    st.markdown(f"""<div style='background:#FFFFFF;border:1px solid #DDE5F0;border-left:7px solid {USJ_BLUE};border-radius:18px;padding:18px 20px;margin:24px 0 16px 0;box-shadow:0 5px 16px rgba(0,0,0,0.05);'><div style='font-size:14px;font-weight:800;color:#667085;margin-bottom:6px;'>Vue générale</div><div style='font-size:24px;font-weight:900;color:{USJ_BLUE};line-height:1.35;'>Q14 - Participation et utilité des workshops</div><div style='font-size:15px;color:#667085;margin-top:8px;'>À gauche : A participé, Pas participé et Pas au courant. À droite : Utile et Pas utile, calculés uniquement parmi les participants.</div></div>""", unsafe_allow_html=True)
    left_col, right_col = st.columns(2, gap="large")

    with left_col:
        fig = go.Figure()
        for pct_col, name, color, n_col in [
            ("A participé (%)", "A participé", USJ_BLUE, "N participants"),
            ("Pas participé (%)", "Pas participé", "#B8C2CC", "N pas participé"),
            ("Pas au courant (%)", "Pas au courant", "#D8DEE8", "N pas au courant"),
        ]:
            fig.add_trace(go.Bar(y=summary["Workshop"], x=summary[pct_col], name=name, orientation="h", marker=dict(color=color), text=summary[pct_col].map(lambda v: f"{v:.1f}%"), textposition="outside", cliponaxis=False, textfont=dict(family="Candara, Arial", size=15), customdata=summary[[n_col,"N total"]].to_numpy(), hovertemplate=f"<b>%{{y}}</b><br>{name}: %{{x:.2f}}%<br>n=%{{customdata[0]}}<br>N=%{{customdata[1]}}<extra></extra>"))
        fig.update_layout(barmode="group", title=dict(text="Participation aux workshops", font=dict(size=20,color=USJ_BLUE)), xaxis_title="Pourcentage", yaxis_title="", legend=dict(orientation="h",yanchor="bottom",y=1.02,xanchor="left",x=0,traceorder="normal",font=dict(size=14)), margin=dict(l=260,r=55,t=110,b=55), bargap=.25,bargroupgap=.08,font=dict(family="Candara, Arial",size=15,color=USJ_TEXT))
        fig.update_xaxes(range=[0,108],ticksuffix="%",dtick=20,showgrid=False,zeroline=False); fig.update_yaxes(automargin=True,showgrid=False,tickfont=dict(size=14))
        theme_layout(fig,height=max(760,82*len(summary)+190),showlegend=True)
        fig.update_xaxes(showgrid=False); fig.update_yaxes(showgrid=False)
        st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False},key="q14_workshops_participation_clustered")

    with right_col:
        fig = go.Figure()
        for pct_col, name, color, n_col in [
            ("Utile (%)", "Utile", USJ_GREEN, "N utile"),
            ("Pas utile (%)", "Pas utile", "#D96C75", "N pas utile"),
        ]:
            fig.add_trace(go.Bar(y=summary["Workshop"], x=summary[pct_col], name=name, orientation="h", marker=dict(color=color), text=summary[pct_col].map(lambda v: f"{v:.1f}%"), textposition="outside", cliponaxis=False, textfont=dict(family="Candara, Arial", size=15), customdata=summary[[n_col,"N participants"]].to_numpy(), hovertemplate=f"<b>%{{y}}</b><br>{name}: %{{x:.2f}}%<br>n=%{{customdata[0]}}<br>Participants=%{{customdata[1]}}<extra></extra>"))
        fig.update_layout(barmode="group", title=dict(text="Utilité parmi les participants", font=dict(size=20,color=USJ_BLUE)), xaxis_title="Pourcentage", yaxis_title="", legend=dict(orientation="h",yanchor="bottom",y=1.02,xanchor="left",x=0,traceorder="normal",font=dict(size=14)), margin=dict(l=260,r=55,t=110,b=55), bargap=.25,bargroupgap=.08,font=dict(family="Candara, Arial",size=15,color=USJ_TEXT))
        fig.update_xaxes(range=[0,108],ticksuffix="%",dtick=20,showgrid=False,zeroline=False); fig.update_yaxes(automargin=True,showgrid=False,tickfont=dict(size=14))
        theme_layout(fig,height=max(760,82*len(summary)+190),showlegend=True)
        fig.update_xaxes(showgrid=False); fig.update_yaxes(showgrid=False)
        st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False},key="q14_workshops_utility_clustered")
