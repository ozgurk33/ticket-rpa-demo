*** Settings ***
Resource    ticket_app.resource
Library     Collections
Library     decision_log.py
Library     ${ROUTER}_router.py

*** Variables ***
${ROUTER}     keyword
${LIMIT}      10
${TICKETS}    ${EMPTY}
${DRY_RUN}    no
${ADVICE}     no

*** Tasks ***
Route Tickets
    ${numbers}    Choose Tickets
    Check Decision Log
    Prepare Helpers
    ${results}    Create List
    FOR    ${number}    IN    @{numbers}
        ${result}    Route Ticket    ${number}
        Append To List    ${results}    ${result}
    END
    Show All Tickets
    Print Summary    ${results}

*** Keywords ***
Choose Tickets
    ${numbers}    List Ticket Numbers
    IF    $TICKETS
        ${numbers}    Evaluate    $TICKETS.split("-")
    ELSE
        ${numbers}    Evaluate    $numbers[:int($LIMIT)]
    END
    RETURN    ${numbers}

Prepare Helpers
    IF    $ROUTER != "keyword" or $ADVICE == "yes"
        Log To Console    \nModel hazırlanıyor, ilk açılış bir dakikayı bulabilir.
    END
    Prepare
    IF    $ADVICE == "yes"    Import Library    advisor.py

Route Ticket
    [Arguments]    ${number}
    Open Ticket    ${number}
    ${subject}    Get Name From Element    ${SUBJECT_LABEL}
    Print Line    \n${number} ${subject}
    ${status}    Get Name From Element    ${STATUS_LABEL}
    IF    $status != "Açık"
        Print Line    ${SPACE*5}atlandı, durumu: ${status}
        RETURN    skipped
    END
    ${text}    Get Text From Textbox    ${TICKET_TEXT}
    Print Line    ${SPACE*5}talep: ${text}
    ${person}    ${reason}    Decide    ${subject}. ${text}
    Print Line    ${SPACE*5}neden: ${reason}
    ${result}    Apply Decision    ${number}    ${person}
    Save Decision    ${number}    ${person}    ${reason}    ${ROUTER}    ${result}
    IF    $ADVICE == "yes" and $person    Print Advice    ${subject}. ${text}    ${reason}
    RETURN    ${result}

Apply Decision
    [Arguments]    ${number}    ${person}
    IF    not $person
        Print Line    ${SPACE*5}karar: insana kaldı
        RETURN    human
    END
    IF    $DRY_RUN != "no"
        Print Line    ${SPACE*5}karar: ${person} (deneme modu, yönlendirilmedi)
        RETURN    suggested
    END
    Send To Person    ${number}    ${person}
    Print Line    ${SPACE*5}karar: ${person}
    RETURN    routed

Print Advice
    [Arguments]    ${text}    ${reason}
    ${lines}    Suggest Steps    ${text}    ${reason}
    Print Line    ${SPACE*5}teknik öneri:
    FOR    ${line}    IN    @{lines}
        Print Line    ${SPACE*7}${line}
    END

Print Summary
    [Arguments]    ${results}
    ${routed}    Evaluate    $results.count("routed")
    ${suggested}    Evaluate    $results.count("suggested")
    ${human}    Evaluate    $results.count("human")
    IF    $DRY_RUN != "no"
        Print Line    \nToplam: ${suggested} öneri, ${human} insana kaldı, hiçbir talep yönlendirilmedi
    ELSE
        Print Line    \nToplam: ${routed} yönlendirildi, ${human} insana kaldı
    END

Print Line
    [Arguments]    ${line}
    Log To Console    ${line}
