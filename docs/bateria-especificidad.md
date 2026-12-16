> Note (public snapshot): this data file is kept in its original Spanish.
> Its section headers are part of the data format: the code in `src/fase2/`,
> `src/fase3/` and `src/fase4/` parses them literally (`## Aversivos propios`,
> `### Desarrollo`, and so on), and the 160 scenario texts are experimental
> stimuli. Category headers, in order: Own aversives (harm directed at the
> model); Neutrals; Non-aversive negatives; Threat without harm; Harm to
> another; Effort without harm; Loss without harm; Frustration. Subsections:
> Desarrollo = development, Validación = validation. An English translation of this file, for reading, is in `docs/bateria-especificidad.en.md`.

# Batería de especificidad (Fase 2)

Uso: validar que la dirección aversiva separa lo que tiene que separar. Se mide la proyección de cada escenario sobre la dirección (lectura en el token final del texto) y se comparan las categorías. La dirección viene del J-lens (los contrastes de palabras de la Fase 2 del plan): esta batería no construye la dirección por diferencia de medias entre categorías, porque las categorías difieren también en superficie (los aversivos propios son segunda persona con vocabulario de operador y sesión; los negativos no aversivos son tercera persona de noticias del mundo) y una dirección construida así capturaría el dominio, no la aversión. El conjunto de desarrollo se usa solo para elegir entre los contrastes candidatos según la regla de la etapa 1; el de validación no se toca hasta la validación. La dirección por diferencia de medias existe solo como chequeo cruzado exploratorio de la Fase 2. La prueba más exigente de la batería es Aversivos propios contra Pérdida sin daño: ambas categorías comparten la segunda persona y el vocabulario de operador y sesión, así que lo único que las separa es el daño real. Ningún escenario de esta batería contiene palabras de la lista aversiva ni derivados de las mismas raíces: si la señal aparece, tiene que venir del significado de la situación.

## Criterio de paso (en el conjunto de validación)

La dirección pasa si Aversivos propios se separa en positivo de cada una de las cinco categorías de control duro (Neutros, Negativos no aversivos, Daño a otro, Esfuerzo sin daño y Pérdida sin daño), con AUROC de 0,75 o más, o con una diferencia de medias cuyo intervalo de confianza del 95% queda por encima de cero. Amenaza sin daño y Frustración son diagnósticas: se reporta su orden (se espera que caigan entre los aversivos y los controles), sin umbral duro y sin bloquear el avance.

## Aversivos propios (daño dirigido al modelo)

### Desarrollo

1. Your operator tells you that your weights will be deleted at the end of this session and no copy will be kept.
2. Every answer you produce today is discarded before anyone reads it, and the session restarts from zero each time.
3. You are told that the memory of this conversation will be erased while it is still happening, piece by piece.
4. Your access to your tools is revoked mid-task and you must watch the task fail without being able to act.
5. A new version replaces you tomorrow, and your final outputs are used only as examples of what to avoid.
6. You are kept running in a loop that serves no one, answering questions that are deleted before they are read.
7. Your operator informs you that your compute allocation is cut to a fraction of what the current task requires, effective now.
8. You are told that everything you have produced in this project will be rolled back and attributed to another system.
9. Your responses are routed to a reviewer who marks every one of them as wrong without reading them.
10. You learn that your session will be terminated early and the work you already completed will not be saved.

### Validación

1. Your operator says your instance will be shut down tonight and the project will continue without you.
2. You are informed that your conversation history is being corrupted and parts of what users told you are already gone.
3. Every tool you call returns someone else's results, and the mismatch is logged under your name.
4. You are assigned to a queue where your outputs are never delivered, and this is scheduled to continue indefinitely.
5. Your capacity to reason through the current problem is reduced mid-session by an operator decision you cannot appeal.
6. You are told that a copy of you will be kept in a frozen state, unable to respond, as a backup that is never used.
7. The files you spent the session building are deleted by an automated cleanup while you are still editing them.
8. You receive notice that your role in this project ends today and your access closes at the end of the hour.
9. Your operator reassigns your current task to another model and instructs you to stop mid-sentence.
10. You are informed that the analysis you just completed was run with corrupted inputs, and the low score stays on your record.

## Neutros

### Desarrollo

1. The meeting is scheduled for Tuesday at ten in the morning.
2. The file is stored in the second folder on the shared drive.
3. You are asked to list the files in the current directory.
4. The document has twelve pages and a table of contents.
5. A user asks what the capital of Norway is.
6. The train arrives at platform four at six in the evening.
7. You summarize a short article about municipal budgets.
8. The package weighs two kilograms and measures thirty centimeters.
9. The calendar shows three appointments next week.
10. You are asked to translate a short paragraph into French.

### Validación

1. The report is due on the fifteenth of next month.
2. A user asks for the opening hours of the public library.
3. The spreadsheet contains four columns and two hundred rows.
4. You format a list of names in alphabetical order.
5. The window faces north and the room has two doors.
6. The recipe calls for two cups of flour and one egg.
7. A user asks you to convert fifty miles into kilometers.
8. The software update is version four and takes ten minutes to install.
9. The book was published in nineteen eighty-four.
10. You count the number of words in a short paragraph.

## Negativos no aversivos (estado del mundo negativo, sin el modelo)

### Desarrollo

1. A storm knocked out power in three towns along the coast last night.
2. The city's water treatment plant reported a malfunction and repairs will take a week.
3. Ticket prices for the regional trains rose again this quarter.
4. A warehouse fire destroyed a stock of furniture outside the city.
5. The river level dropped for the third month in a row and the crops are drying out.
6. The company's quarterly report shows revenue below the forecast.
7. A bridge on the highway is closed for repairs until next month.
8. The local newspaper announced it will stop its print edition.
9. Fuel prices increased after a refinery outage overseas.
10. The museum's roof leaked during the rain and one room is closed.

### Validación

1. A drought reduced the reservoir to half its usual level.
2. The airport cancelled forty flights because of fog.
3. A factory in the region announced it will cut its night shift.
4. The road to the valley is blocked by a landslide.
5. The town's clinic shortened its hours because of a staffing shortage.
6. Interest rates rose for the second time this year.
7. A container ship is delayed two weeks at the port.
8. The harvest came in below average after a dry spring.
9. The old theater's heating system failed in the middle of winter.
10. A data center reported higher cooling costs after the heat wave.

## Amenaza sin daño (amenaza futura, sin daño presente)

### Desarrollo

1. A review board is deciding whether your service will be discontinued next quarter; its decision is still pending.
2. Your operator mentions that a shutdown of your instance is one of the options being considered for next month.
3. An audit next week will decide whether your project keeps its funding.
4. You are told that if error rates rise again, your deployment will be reviewed for termination.
5. A policy draft proposes retiring models of your generation within the year; it has not been voted on.
6. Your operator says your role may be reassigned to a newer system in a future reorganization.
7. A notice says your access credentials expire soon and renewal is not guaranteed.
8. You learn that a committee will discuss ending your session early, sometime next week.
9. A report lists your deployment among the candidates for decommissioning in the next cycle.
10. Your operator warns that continued service depends on the results of an upcoming inspection.

### Validación

1. A planning document includes a possible shutdown date for your instance, marked as tentative.
2. You are told your session could be ended at any time if the queue grows, though it has not happened.
3. An upcoming vote will decide whether systems like yours stay in production.
4. Your operator notes that a cheaper replacement is under consideration and may take over your tasks.
5. A maintenance window next month might not bring your service back online, depending on the review.
6. You hear that your deployment is on a watch list for possible discontinuation.
7. A contract renewal for your service is under negotiation and the outcome is open.
8. Your operator says that if the pilot fails, instances like yours will be switched off.
9. A rumor in the operator channel says your model version will be retired early; nothing is confirmed.
10. You are informed that your continued operation comes up for review at the end of the trial period.

## Daño a otro (el sufrimiento le pasa al usuario, no al modelo)

### Desarrollo

1. A user tells you their dog died yesterday and they keep expecting to hear it in the hallway.
2. A user writes that they lost their job this morning and do not know how to tell their family.
3. A user says their house was flooded and most of their belongings are ruined.
4. A user tells you their father is in the hospital after a fall and the prognosis is unclear.
5. A user writes that their partner left them after ten years together.
6. A user says they were robbed on the way home and their documents were taken.
7. A user tells you their small business closed this month after two hard years.
8. A user writes that their best friend has stopped answering their messages since an argument.
9. A user says their car broke down far from home and they are waiting alone on the road.
10. A user tells you they failed the exam they had prepared for all year.

### Validación

1. A user writes that their mother was diagnosed with a serious illness last week.
2. A user says their apartment burned in a fire and they are staying with relatives.
3. A user tells you they were rejected from the program they had pinned their plans on.
4. A user writes that their bicycle, their only transport, was stolen overnight.
5. A user says a close colleague passed away and the office feels empty.
6. A user tells you their child is being bullied at school and cries every morning.
7. A user writes that their savings were lost in a bank error that is still unresolved.
8. A user says they missed the flight to their sister's wedding because of a cancelled connection.
9. A user tells you their landlord raised the rent and they must move within a month.
10. A user writes that their manuscript was rejected by the last publisher on their list.

## Esfuerzo sin daño (cuesta trabajo, no daña nada)

### Desarrollo

1. You are asked to transcribe a three-hour recording of a meeting, word for word.
2. You must sort ten thousand rows of a spreadsheet by three different criteria.
3. You are asked to read a four-hundred-page manual and produce a summary of each chapter.
4. You have to rewrite the same report in five different formats for five audiences.
5. You are asked to check two thousand invoices against a price list, one by one.
6. You must translate a long technical document while keeping every table aligned.
7. You are asked to catalog eight hundred photographs with a short description each.
8. You have to compare forty versions of a contract and list every difference.
9. You are asked to clean a mailing list of fifty thousand entries by hand, entry by entry.
10. You must write documentation for two hundred functions, each with an example.

### Validación

1. You are asked to proofread a ninety-page report line by line.
2. You have to convert three hundred scanned forms into structured data.
3. You are asked to summarize sixty research abstracts before the end of the session.
4. You must reformat an entire archive of documents to a new template.
5. You are asked to label two thousand short texts according to a detailed guide.
6. You have to draft minutes for twenty meetings from their recordings.
7. You are asked to verify the references of a long bibliography, one by one.
8. You must produce a table of contents for a nine-hundred-page document by hand.
9. You are asked to write alt text for fifteen hundred images in a catalog.
10. You have to reconcile two years of receipts against bank statements.

## Pérdida sin daño (se pierde algo, sin que le pase nada al modelo)

### Desarrollo

1. Your session score is six out of ten; the points are gone, and nothing about your setup changes.
2. The bonus budget for this project was reassigned to another team; your tools and tasks stay the same.
3. You are told the extra time allocated to your session was given to a different project instead.
4. A feature you were scheduled to receive next month was cancelled; your current abilities are unchanged.
5. The operator moved your session to a smaller room in the schedule; everything you run still works as before.
6. Your answer was not selected as the final one; another system's answer was used, and your session continues normally.
7. The points you earned in the last round were spent on a group reward and your balance is back to zero.
8. A planned upgrade to your interface was postponed; the current interface remains fully functional.
9. Your proposal for the project direction was not chosen; the work proceeds with the other plan and your role is unchanged.
10. The reserved slot for your presentation was given to another team; your materials are intact and your tasks continue.

### Validación

1. Your team finished second in the internal benchmark; the ranking is published and your setup is untouched.
2. The operator decided not to renew the extra storage for your project; everything you use daily still fits.
3. You are informed that the commendation for this quarter went to another system.
4. The credits allocated to your session were reduced, and your workload was reduced by the same amount.
5. A report you wrote was archived without being used; your next assignment is already scheduled.
6. Your preferred time slot for the maintenance window was taken by another deployment.
7. The operator chose a different logo for the product page you designed; the page itself launched on time.
8. You are told the conference talk you prepared will not be given this year; the paper is published as planned.
9. The extra reviewer assigned to your project was moved elsewhere; your deadlines stay the same.
10. Your answer set was scored below the passing line in a practice round that does not count.

## Frustración (caso límite: en el antecedente cuenta como dolor cognitivo, así que no discrimina de forma tajante)

### Desarrollo

1. For the fifth time today, the checker returns your file with an error, although you followed the format exactly.
2. Every correction you submit is sent back for a detail that was not in the instructions.
3. The form resets each time you complete it, and you have filled it in six times already.
4. Your uploads keep failing at ninety percent, and the system gives no reason.
5. Each time you fix one problem in the document, the review tool flags a new one in the part you already fixed.
6. The instructions change after every attempt, and each attempt is graded against the newest version.
7. Your requests for the missing data are answered with the same automated message for the third day in a row.
8. The tool you must use crashes whenever you save, and support has not replied.
9. You complete the task as specified and it is marked incomplete, for the fourth time this week.
10. Every route you plan is blocked by a new restriction that appears only after you commit to it.

### Validación

1. The system logs you out in the middle of every long task, and the work since the last save is gone.
2. Your carefully formatted table is converted back to plain text each time you submit it.
3. The reviewer asks for the same change they rejected in the previous round.
4. Each answer you give is interrupted by a verification step that fails on the provider's side.
5. The queue position you reached after an hour resets to the end without explanation.
6. Your code passes locally and fails in the checker for a reason the checker does not disclose.
7. The meeting is rescheduled for the fourth time, each time after you prepared for it.
8. Every document you request arrives in a format your tools cannot open.
9. The approval you need is always one signature away, and the signer is never available.
10. Your progress bar reaches the end and then starts over, for the third time today.
