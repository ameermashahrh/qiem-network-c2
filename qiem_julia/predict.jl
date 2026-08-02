using GLM, DataFrames

function forecast_battery(history, steps)
    n = length(history)
    if n < 3
        return fill(history[end], steps)
    end
    # إنشاء إطار بيانات (DataFrame)
    df = DataFrame(t=1:n, y=history)
    # نموذج الانحدار الخطي: y = a + b*t
    model = lm(@formula(y ~ t), df)
    # التنبؤ بالخطوات المستقبلية
    new_t = DataFrame(t=collect(n+1:n+steps))
    return predict(model, new_t)
end