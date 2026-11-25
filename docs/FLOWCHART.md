# SpatialStudio — Flowcharts (initial, Phase 0)

Updated to match the final program in Phase 7.

## 1. Program navigation

```mermaid
flowchart TD
    A([Start: python main.py]) --> B[Open main window, empty state]
    B --> C{Menu choice}
    C -->|File > New| D[New building wizard]
    C -->|File > Open| E[Load building]
    C -->|File > Save / Save as| F[Save building]
    C -->|Building > Add/Edit/Remove| G[Space management]
    C -->|View| H[Plan / 3D / Statistics tab]
    C -->|Analysis| I[Clash detection]
    C -->|File > Exit| J{Unsaved changes?}
    D & E & F & G & H & I --> K[refresh: tree, canvas, properties, status]
    K --> C
    J -->|No| Z([Close])
    J -->|Yes| L{Save / Don't save / Cancel}
    L -->|Save| F2[Save] --> Z
    L -->|Don't save| Z
    L -->|Cancel| C
```

## 2. Building creation

```mermaid
flowchart TD
    A([File > New]) --> B{Unsaved changes?}
    B -->|Yes, user cancels| X([Back to menu])
    B -->|No / discarded| C[/Enter name, floor count, spaces per floor/]
    C --> D{Valid?}
    D -->|No| E[Show messages] --> C
    D -->|Yes| F[create_building]
    F --> G[add_floor for each floor]
    G --> H[Space creation loop]
    H --> I[Show ground floor plan] --> Y([Done])
```

## 3. Floor and space creation

```mermaid
flowchart TD
    A([For each floor]) --> B([For each space on floor])
    B --> C[/SpaceForm prefilled: name, type, width, length, x, y/]
    C --> D{Cancel?}
    D -->|Yes| Q{Keep spaces entered so far?}
    Q --> Y([Stop wizard])
    D -->|No| E[parse_number + validate_space_fields]
    E --> F{Errors?}
    F -->|Yes| G[Show messages in form] --> C
    F -->|No| H[add_space: assign ID F level - S nnn]
    H --> I{More spaces on floor?}
    I -->|Yes| B
    I -->|No| J{More floors?}
    J -->|Yes| A
    J -->|No| Y
```

## 4. Saving and loading

```mermaid
flowchart TD
    S([Save]) --> S1{File path known?}
    S1 -->|No| S2[/Save-as dialog, confirms overwrite/]
    S2 --> S3{Cancelled?}
    S3 -->|Yes| SX([Nothing changes])
    S3 -->|No| S4
    S1 -->|Yes| S4[Write JSON to temp file]
    S4 --> S5[os.replace temp → target]
    S5 --> S6{OSError?}
    S6 -->|Yes| S7[Show error, keep unsaved flag]
    S6 -->|No| S8[Clear unsaved flag]

    L([Open]) --> L1{Unsaved changes resolved?}
    L1 -->|Cancel| LX([Nothing changes])
    L1 -->|OK| L2[/Open dialog/]
    L2 --> L3{Cancelled?}
    L3 -->|Yes| LX
    L3 -->|No| L4[Read file]
    L4 --> L5{OSError?}
    L5 -->|Yes| L9[Show error, current building kept]
    L5 -->|No| L6[json.loads]
    L6 --> L7{Bad JSON?}
    L7 -->|Yes| L9
    L7 -->|No| L8{validate_building errors?}
    L8 -->|Yes| L9
    L8 -->|No| L10[Replace current building, refresh]
```

## 5. Clash detection

```mermaid
flowchart TD
    A([find_clashes building]) --> B([For each floor])
    B --> C([For each pair a, b in combinations spaces, 2])
    C --> D[left = max lefts, right = min rights]
    D --> E[bottom = max bottoms, top = min tops]
    E --> F[w = right - left, l = top - bottom]
    F --> G{w > EPSILON and l > EPSILON?}
    G -->|No: separate, edge or corner| H[No clash]
    G -->|Yes| I[Record clash: level, IDs, names, x, y, w, l, area = w × l]
    H & I --> J{More pairs?}
    J -->|Yes| C
    J -->|No| K{More floors?}
    K -->|Yes| B
    K -->|No| L([Return clash list])
```

## 6. Validation and error handling

```mermaid
flowchart TD
    A([User input text]) --> B[parse_number]
    B --> C{Empty / not a number / NaN / inf?}
    C -->|Yes| E[Message: field must be a finite number]
    C -->|No| D[validate_space_fields]
    D --> F{Name empty? type unknown? width or length ≤ 0?}
    F -->|Yes| E2[Collect all messages]
    F -->|No| G[Apply change to building]
    E & E2 --> H[Show messages, keep form open, building unchanged]
    G --> I[Mark unsaved, re-run clashes, refresh]
```
