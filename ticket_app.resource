*** Settings ***
Library     FlaUILibrary    screenshot_on_failure=False
Resource    ${SCREEN}.resource

*** Variables ***
${SCREEN}    demo_screen
${DELAY}     1.5s

*** Keywords ***
Open Ticket
    [Arguments]    ${number}
    Element Should Exist    ${WINDOW}
    Set Text To Textbox    ${SEARCH_BOX}    ${number}
    Sleep    ${DELAY}
    Select Listbox Item By Name    ${TICKET_LIST}    ${number}
    Wait Until Keyword Succeeds    5x    300ms    Name Should Be    ${number}    ${NUMBER_LABEL}
    Sleep    ${DELAY}

Take Ticket
    Invoke Button    ${TAKE_BUTTON}
    Wait Until Element Is Enabled    ${MESSAGE_BOX}    10x    300ms
    Sleep    ${DELAY}

Send Message And Close
    [Arguments]    ${number}    ${message}
    Set Text To Textbox    ${MESSAGE_BOX}    ${message}
    Sleep    ${DELAY}
    Name Should Be    ${number}    ${NUMBER_LABEL}
    Invoke Button    ${CLOSE_BUTTON}
    Wait Until Keyword Succeeds    5x    300ms    Name Should Be    Kapalı    ${STATUS_LABEL}

Send To Person
    [Arguments]    ${number}    ${person}
    Select Combobox Item By Name    ${PERSON_BOX}    ${person}
    Sleep    ${DELAY}
    Name Should Be    ${number}    ${NUMBER_LABEL}
    Invoke Button    ${ROUTE_BUTTON}
    Wait Until Keyword Succeeds    5x    300ms    Name Should Be    ${person}    ${ASSIGNEE_LABEL}

List Ticket Numbers
    Element Should Exist    ${WINDOW}
    Wait Until Keyword Succeeds    5x    1s    Set Text To Textbox    ${SEARCH_BOX}    ${EMPTY}
    ${numbers}    Get All Names From Listbox    ${TICKET_LIST}
    RETURN    ${numbers}

Show All Tickets
    Set Text To Textbox    ${SEARCH_BOX}    ${EMPTY}
