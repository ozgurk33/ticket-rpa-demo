# Web sürümü: kopyalanacak kodlar

Eski dosyaların hiçbirine dokunma. Aşağıdaki üç kodu, `route_tickets.robot` dosyasının olduğu klasörde **üç yeni dosyaya** yapıştır. Kod kutusunun sağ üstündeki kopyala düğmesi hepsini alır, parça seçmene gerek yok.

## 1. Paketi kur (terminale)

```powershell
.\.venv\Scripts\python -m pip install robotframework-seleniumlibrary==6.10.0
```

## 2. Yeni dosya: `web_app.resource` (hepsini al)

```robotframework
*** Settings ***
Library    SeleniumLibrary    run_on_failure=NONE

*** Variables ***
${URL}              DOLDUR
${SEARCH_BOX}       css:DOLDUR
${SUBJECT_LABEL}    css:DOLDUR
${STATUS_LABEL}     css:DOLDUR
${TICKET_TEXT}      css:DOLDUR
${TAKE_BUTTON}      css:DOLDUR
${PERSON_BOX}       css:DOLDUR
${MESSAGE_BOX}      css:DOLDUR

*** Keywords ***
List Ticket Numbers
    Open Browser    ${URL}    edge
    Wait Until Element Is Visible    ${SEARCH_BOX}    5 minutes

Open Ticket
    [Arguments]    ${number}
    Go To    ${URL}
    Wait Until Element Is Visible    ${SEARCH_BOX}    10s
    Input Text    ${SEARCH_BOX}    ${number}
    Press Keys    ${SEARCH_BOX}    ENTER
    ${link}    Set Variable    xpath://table//*[not(*)][normalize-space()='${number}']
    Wait Until Element Is Visible    ${link}    10s
    Click Element    ${link}
    Wait Until Element Is Visible    ${SUBJECT_LABEL}    10s

Get Name From Element
    [Arguments]    ${address}
    ${text}    Get Text    ${address}
    RETURN    ${text}

Get Text From Textbox
    [Arguments]    ${address}
    ${text}    Get Text    ${address}
    RETURN    ${text}

Show All Tickets
    Close All Browsers
```

## 3. Yeni dosya: `try_screen.robot` (hepsini al)

```robotframework
*** Settings ***
Resource    web_app.resource

*** Tasks ***
Try Screen
    List Ticket Numbers
    Open Ticket    ${TICKET}
    Sleep    3s
    Click Element    ${TAKE_BUTTON}
    Wait Until Element Is Enabled    ${MESSAGE_BOX}    10s
    Sleep    3s
    Select From List By Label    ${PERSON_BOX}    ${PERSON}
    Sleep    3s
    Input Text    ${MESSAGE_BOX}    Deneme mesajı
    Sleep    10s
    Close All Browsers
```

## 4. Yeni dosya: `route_tickets_web.robot` (hepsini al)

```robotframework
*** Settings ***
Resource    web_app.resource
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
```

## 5. Değiştireceğin yerler

**`web_app.resource` içinde 8 tane `DOLDUR` var.** `URL`, talep listesi sayfasının adresi. Diğerleri için:

1. Sayfada o alana sağ tıkla, **İncele** de.
2. Açılan panelde işaretli satıra sağ tıkla, **Copy**, **Copy selector** de.
3. `css:` kalsın, `DOLDUR` yerine yapıştır.

| Ad | Sayfadaki karşılığı |
|---|---|
| `SEARCH_BOX` | Talep arama kutusu |
| `SUBJECT_LABEL` | Açılan talebin konusu |
| `STATUS_LABEL` | Talebin durumu |
| `TICKET_TEXT` | Talebin açıklaması |
| `TAKE_BUTTON` | Talebe Alındı düğmesi |
| `PERSON_BOX` | Kişi seçme kutusu |
| `MESSAGE_BOX` | Mesaj kutusu |

**`route_tickets_web.robot` içinde** `"Açık"` yazan satır: deneyeceğin talebin durumu ekranda farklı yazıyorsa tırnak içine onu yaz.

## 6. Çalıştır

Düğme, seçim ve yazı denemesi. Yönlendirme ve kapatma düğmelerine basmaz, ama **Talebe Alındı düğmesine gerçekten basar**:

```powershell
.\.venv\Scripts\python -m robot -v TICKET:NUMARA -v "PERSON:Ad Soyad" try_screen.robot
```

Talebi okuyup kime göndereceğini yazar, yönlendirmez:

```powershell
.\.venv\Scripts\python -m robot -v DRY_RUN:yes -v TICKETS:NUMARA route_tickets_web.robot
```

Doldurduğun `web_app.resource` dosyasını bu depoya geri yükleme, içinde gerçek sayfa adresi olur.
