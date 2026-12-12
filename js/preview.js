import { app } from "../../scripts/app.js";

app.registerExtension({
    name: "NG8.MusicEnhancer.Preview",

    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== "NG8MusicEnhancer") return;

        const created = nodeType.prototype.onNodeCreated;

        nodeType.prototype.onNodeCreated = function() {
            const result = created?.apply(this, arguments);

            const sizes = {
                description: 180,
                tags: 180,
                lyrics: 300,
                custom_system_prompt: 100
            };

            for (const widget of this.widgets || []) {
                const height = sizes[widget.name];
                if (!height) continue;

                widget.options ??= {};
                widget.options.getMinHeight = () => height + 8;
                widget.options.getHeight = () => height + 8;

                if (widget.element) {
                    widget.element.style.minHeight = "";
                    widget.element.style.boxSizing = "border-box";
                }
            }

            const size = this.computeSize();

            this.setSize([
                Math.max(this.size[0], 440, size[0]),
                Math.max(this.size[1], size[1])
            ]);

            this.setDirtyCanvas(true, true);
            return result;
        };

        const executed = nodeType.prototype.onExecuted;

        nodeType.prototype.onExecuted = function(message) {
            executed?.apply(this, arguments);

            const text = message?.text?.[0];
            if (!text) return;

            let widget = this.widgets?.find(
                w => w.name === "generated_preview"
            );

            if (!widget) {
                const area = document.createElement("textarea");
                area.readOnly = true;
                area.style.width = "100%";
                area.style.boxSizing = "border-box";

                widget = this.addDOMWidget(
                    "generated_preview",
                    "NG8_PREVIEW",
                    area,
                    {
                        serialize: false,
                        getMinHeight: () => 260,
                        getHeight: () => 260,
                        getValue: () => area.value,
                        setValue: value => {
                            area.value = value;
                        }
                    }
                );

                widget.serialize = false;

                const size = this.computeSize();

                this.setSize([
                    Math.max(this.size[0], 440),
                    Math.max(this.size[1], size[1])
                ]);
            }

            widget.value = text;
            this.setDirtyCanvas(true, true);
        };
    }
});
