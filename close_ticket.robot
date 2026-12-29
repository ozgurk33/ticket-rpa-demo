*** Settings ***
Resource    ticket_app.resource

*** Variables ***
${TICKET_NUMBER}    ${EMPTY}
${MESSAGE}          İşleminiz tamamlandı

*** Tasks ***
Close Ticket
    Should Not Be Empty    ${TICKET_NUMBER}    Talep numarası ver, örnek: -v TICKET_NUMBER:1010
    Open Ticket    ${TICKET_NUMBER}
    Take Ticket
    Send Message And Close    ${TICKET_NUMBER}    ${MESSAGE}
