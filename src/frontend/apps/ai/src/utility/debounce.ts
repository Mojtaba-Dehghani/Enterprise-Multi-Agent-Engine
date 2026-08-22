type DebouncedFunction<T extends (...args: any[]) => any> = {
    (...args: Parameters<T>): void
    cancel: () => void
    flush: () => ReturnType<T> | undefined
}

export function debounce<T extends (...args: any[]) => any>(
    fn: T,
    wait: number
): DebouncedFunction<T> {
    let timer: ReturnType<typeof setTimeout> | null = null
    let lastArgs: Parameters<T> | null = null
    let lastThis: any
    let result: ReturnType<T> | undefined

    const debounced = function (this: any, ...args: Parameters<T>) {
        lastArgs = args
        lastThis = this

        if (timer) clearTimeout(timer)

        timer = setTimeout(() => {
            timer = null
            if (lastArgs) {
                result = fn.apply(lastThis, lastArgs)
                lastArgs = null
            }
        }, wait)
    } as DebouncedFunction<T>

    debounced.cancel = () => {
        if (timer) {
            clearTimeout(timer)
            timer = null
        }
        lastArgs = null
    }

    debounced.flush = () => {
        if (timer && lastArgs) {
            clearTimeout(timer)
            timer = null
            result = fn.apply(lastThis, lastArgs)
            lastArgs = null
        }
        return result
    }

    return debounced
}