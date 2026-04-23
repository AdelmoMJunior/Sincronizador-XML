# -*- coding: utf-8 -*-
"""
Summary report generator for Sincronizador XML.
Generates HTML summary for the email body.
"""

from xml_parser import format_cnpj


def generate_summary_html(month_data, period_display):
    """
    Generate an HTML summary of the month's notes.
    month_data: result from xml_parser.parse_month_data()
    period_display: e.g. '03/2026'
    Returns HTML string.
    """
    company = month_data["company"]
    cnpj_fmt = format_cnpj(company["cnpj"]) if company["cnpj"] else "N/A"
    razao = company["razao_social"] or "N/A"

    total_auth = month_data["total_authorized"]
    total_canc = month_data["total_cancelled"]
    cfop_summary = month_data["cfop_summary"]

    # Build CFOP rows
    cfop_rows = ""
    sorted_cfops = sorted(cfop_summary.keys())
    total_cfop_valor = 0.0
    total_cfop_count = 0
    for cfop in sorted_cfops:
        data = cfop_summary[cfop]
        cfop_rows += """
            <tr>
                <td style="padding: 8px 12px; border-bottom: 1px solid #e0e0e0; text-align: center;">{cfop}</td>
                <td style="padding: 8px 12px; border-bottom: 1px solid #e0e0e0; text-align: center;">{count}</td>
                <td style="padding: 8px 12px; border-bottom: 1px solid #e0e0e0; text-align: right;">R$ {valor}</td>
            </tr>
        """.format(
            cfop=cfop,
            count=data["count"],
            valor=_format_currency(data["valor"]),
        )
        total_cfop_valor += data["valor"]
        total_cfop_count += data["count"]

    # CFOP total row
    cfop_total_row = ""
    if sorted_cfops:
        cfop_total_row = """
            <tr style="background-color: #f0f0f0; font-weight: bold;">
                <td style="padding: 8px 12px; text-align: center;">TOTAL</td>
                <td style="padding: 8px 12px; text-align: center;">{count}</td>
                <td style="padding: 8px 12px; text-align: right;">R$ {valor}</td>
            </tr>
        """.format(
            count=total_cfop_count,
            valor=_format_currency(total_cfop_valor),
        )

    html = u"""
    <html>
    <head>
        <meta charset="utf-8">
    </head>
    <body style="font-family: Arial, Helvetica, sans-serif; color: #333; max-width: 700px; margin: 0 auto; padding: 20px;">
        
        <!-- Header -->
        <div style="background-color: #1a5276; color: white; padding: 20px; border-radius: 8px 8px 0 0; text-align: center;">
            <h2 style="margin: 0 0 5px 0;">Sincronizador XML</h2>
            <p style="margin: 0; font-size: 14px; opacity: 0.9;">Resumo de Notas Fiscais - {period}</p>
        </div>
        
        <!-- Company Info -->
        <div style="background-color: #f7f9fc; padding: 15px 20px; border: 1px solid #ddd; border-top: none;">
            <table style="width: 100%;">
                <tr>
                    <td style="padding: 4px 0;"><strong>Razão Social:</strong></td>
                    <td style="padding: 4px 0;">{razao}</td>
                </tr>
                <tr>
                    <td style="padding: 4px 0;"><strong>CNPJ:</strong></td>
                    <td style="padding: 4px 0;">{cnpj}</td>
                </tr>
                <tr>
                    <td style="padding: 4px 0;"><strong>Período:</strong></td>
                    <td style="padding: 4px 0;">{period}</td>
                </tr>
            </table>
        </div>

        <!-- Summary -->
        <div style="padding: 20px; border: 1px solid #ddd; border-top: none;">
            <h3 style="color: #1a5276; margin-top: 0;">Resumo Geral</h3>
            <table style="width: 100%; border-collapse: collapse;">
                <tr>
                    <td style="padding: 10px; background-color: #d4efdf; border-radius: 4px; text-align: center; width: 33%;">
                        <div style="font-size: 28px; font-weight: bold; color: #27ae60;">{auth}</div>
                        <div style="font-size: 13px; color: #555;">Notas Autorizadas</div>
                        <div style="font-size: 14px; font-weight: bold; color: #27ae60; margin-top: 5px;">R$ {v_auth}</div>
                    </td>
                    <td style="width: 10px;"></td>
                    <td style="padding: 10px; background-color: #fadbd8; border-radius: 4px; text-align: center; width: 33%;">
                        <div style="font-size: 28px; font-weight: bold; color: #e74c3c;">{canc}</div>
                        <div style="font-size: 13px; color: #555;">Notas Canceladas</div>
                        <div style="font-size: 14px; font-weight: bold; color: #e74c3c; margin-top: 5px;">R$ {v_canc}</div>
                    </td>
                    <td style="width: 10px;"></td>
                    <td style="padding: 10px; background-color: #fcf3cf; border-radius: 4px; text-align: center; width: 33%;">
                        <div style="font-size: 28px; font-weight: bold; color: #f1c40f;">{inut}</div>
                        <div style="font-size: 13px; color: #555;">Notas Inutilizadas</div>
                    </td>
                </tr>
            </table>
        </div>

        <!-- CFOP Breakdown -->
        <div style="padding: 20px; border: 1px solid #ddd; border-top: none; border-radius: 0 0 8px 8px;">
            <h3 style="color: #1a5276; margin-top: 0;">Resumo por CFOP (Notas Autorizadas)</h3>
            {cfop_table}
        </div>

        <!-- Footer -->
        <div style="text-align: center; padding: 15px; font-size: 11px; color: #999;">
            <p>Enviado automaticamente pelo Sincronizador XML</p>
        </div>

    </body>
    </html>
    """.format(
        period=period_display,
        razao=razao,
        cnpj=cnpj_fmt,
        auth=total_auth,
        canc=total_canc,
        inut=month_data.get("total_inutilizadas", 0),
        v_auth=_format_currency(total_cfop_valor),
        v_canc=_format_currency(month_data.get("valor_total_cancelled", 0.0)),
        cfop_table=_build_cfop_table(cfop_rows, cfop_total_row, sorted_cfops),
    )

    return html


def _build_cfop_table(cfop_rows, cfop_total_row, sorted_cfops):
    """Build the CFOP table HTML."""
    if not sorted_cfops:
        return '<p style="color: #999; text-align: center;">Nenhuma nota autorizada encontrada no período.</p>'

    return """
        <table style="width: 100%; border-collapse: collapse; border: 1px solid #ddd;">
            <thead>
                <tr style="background-color: #1a5276; color: white;">
                    <th style="padding: 10px 12px; text-align: center;">CFOP</th>
                    <th style="padding: 10px 12px; text-align: center;">Qtd. Itens</th>
                    <th style="padding: 10px 12px; text-align: right;">Valor Total</th>
                </tr>
            </thead>
            <tbody>
                {rows}
                {total}
            </tbody>
        </table>
    """.format(rows=cfop_rows, total=cfop_total_row)


def _format_currency(value):
    """Format a float as Brazilian currency (without R$)."""
    formatted = "{:,.2f}".format(value)
    # Convert from 1,234.56 to 1.234,56
    formatted = formatted.replace(",", "X").replace(".", ",").replace("X", ".")
    return formatted
