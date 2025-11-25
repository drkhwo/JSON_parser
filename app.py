import streamlit as st
import json
import io

# --- Настройки ---
EXCLUDED_EVENTS = {'user_bio_short_summary', 'dialogue_summary'}


def get_sort_key(entry):
    return entry.get('createdAt') or entry.get('timestamp') or ""


# --- Интерфейс приложения ---
st.title("📄 JSON to TXT Converter")
st.write("Загрузите JSON файл из Langfuse, чтобы получить отформатированные отчеты.")

# 1. Загрузчик файла
uploaded_file = st.file_uploader("Выберите JSON файл", type="json")

if uploaded_file is not None:
    try:
        # Читаем загруженный файл
        data = json.load(uploaded_file)

        # --- Логика обработки (как в нашем скрипте) ---

        # 1. Фильтрация
        filtered_data = [
            entry for entry in data
            if entry.get('name') not in EXCLUDED_EVENTS
        ]

        # 2. Сортировка
        filtered_data.sort(key=get_sort_key)

        summary_counter = 0

        # Буферы для сохранения результатов в памяти (вместо диска)
        txt_buffer = io.StringIO()
        json_output_data = []

        for entry in filtered_data:
            original_name = entry.get('name', 'N/A')

            # Логика нейминга
            summary_tag = ""
            if "_merged" in original_name:
                sequence = "+".join(str(i) for i in range(1, summary_counter + 1))
                summary_tag = f"#Summary {sequence}"
            else:
                summary_counter += 1
                summary_tag = f"#Summary {summary_counter}"

            # Извлечение Input
            input_raw = entry.get('input', '')
            input_text = ""
            if isinstance(input_raw, list):
                for msg in input_raw:
                    content = msg.get('content', '')
                    if isinstance(content, str):
                        input_text += f"{content}\n"
                    else:
                        input_text += f"{json.dumps(content, ensure_ascii=False)}\n"
            elif isinstance(input_raw, dict):
                input_text = json.dumps(input_raw, ensure_ascii=False)
            else:
                input_text = str(input_raw)

            # Извлечение Output
            output_raw = entry.get('output', '')
            output_text = ""
            if isinstance(output_raw, dict):
                if 'content' in output_raw:
                    output_text = output_raw['content']
                else:
                    output_text = json.dumps(output_raw, ensure_ascii=False)
            elif isinstance(output_raw, list):
                output_text = json.dumps(output_raw, ensure_ascii=False)
            else:
                output_text = str(output_raw)

            cleaned_input = input_text.strip()
            cleaned_output = output_text.strip()

            # Запись в TXT буфер
            txt_buffer.write(f"# {original_name}\n")
            txt_buffer.write(f"{summary_tag}\n")
            txt_buffer.write("##Input\n")
            txt_buffer.write(f"{cleaned_input}\n")
            txt_buffer.write("##Output\n")
            txt_buffer.write(f"{cleaned_output}\n")
            txt_buffer.write("\n---\n\n")

            # Сбор данных для JSON
            json_record = {
                "name": original_name,
                "summary_tag": summary_tag,
                "input": cleaned_input,
                "output": cleaned_output
            }
            json_output_data.append(json_record)

        # --- Результат ---
        st.success(f"Обработано событий: {len(filtered_data)}")

        # Создаем имя файлов на основе имени загруженного файла
        base_name = uploaded_file.name.replace('.json', '')

        # Кнопка скачивания TXT
        st.download_button(
            label="⬇️ Скачать TXT",
            data=txt_buffer.getvalue(),
            file_name=f"{base_name}_extracted.txt",
            mime="text/plain"
        )

        # Кнопка скачивания JSON
        json_str = json.dumps(json_output_data, ensure_ascii=False, indent=4)
        st.download_button(
            label="⬇️ Скачать JSON",
            data=json_str,
            file_name=f"{base_name}_extracted.json",
            mime="application/json"
        )

    except Exception as e:
        st.error(f"Произошла ошибка при обработке файла: {e}")
