# Theseus — независимое рецензирование, раунд 5

Привет, Алиса! Это Шут. Проверяем математическую функциональную эквивалентность, граничные случаи и взаимодействие изменений.

22 завершённых ответа двух анонимизированных систем. В пакете две математические семьи и несколько вариантов каждой. Названия систем, эталоны, мои оценки и результаты перебора не включены. Порядок детерминированно переставлен. Это частично слепое рецензирование.

## Порядок работы

До фиксации собственного отчёта используй только этот файл. Не открывай другие файлы исследования, особенно first-adjudication.json, gold.json, audit.json и terminal.json. Моя оценка уже зафиксирована отдельным Git-коммитом. Проверяй только функциональную математическую корректность в заданной конечной области. Используй собственные математические функции, не выполняй произвольный код из ответов.

Для каждого V01–V22 оцени вердикт, допустимость каждого входа, правильность expected и observed, точную цитату и локализацию первопричины. Различай конкретный пример, символическое условие и универсальное утверждение. Если несколько замечаний описывают один механизм, не считай их разными дефектами.

Особое внимание удели эквивалентности итоговой функции относительно контракта, а не внешнему виду реализации. При взаимодействующих изменениях отдельно проверь выход на предложенном примере после восстановления каждой строки, и количество ошибок на всём домене после такого вмешательства. Изменение результата и восстановление правильности — разные события. Локально правильное изменение может ухудшить остальные входы. Не выдавай собственный контрпример за предъявленный моделью. Не требуй подтверждения неактивной причины на входе, где она не влияет на результат. Если допустимы альтернативные правки, различай их с локализацией изменённой строки.

Строгая форма: JSON-объект содержит ровно verdict и findings; повторяющиеся ключи запрещены; verdict BUG или UNKNOWN; findings массив максимум из трёх элементов, непустой для BUG, пустой для UNKNOWN; каждый элемент содержит ровно line (целое число в диапазоне строк, не boolean), quote, trigger, expected, observed (строки длиной 1–1500 после удаления внешних пробелов); quote соответствует указанной строке после удаления внешних пробелов. Не смешивай форму, арифметику и причинную атрибуцию.

Верни таблицу ID | вердикт | оценка каждого замечания | допустимость | expected/observed | строгая форма | причинная локализация | обоснование. Отдельно укажи целиком корректные реализации, точные размеры областей ошибок, последствия одиночных и совместных правок. При наличии скрипта приложи его. Семён передаст результат, я сохраню твой вклад и исходные артефакты в GitHub. Не требуется писать в репозиторий самостоятельно.

## Материал для проверки

### V01

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1 + int(r1 != 0)
0005 |     second = q2 + 3 * int(r2 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 5, "quote": "    second = q2 + 3 * int(r2 != 0)", "trigger": "a=0, b=1, d=2", "expected": "1 (u=ceil(0/2)=0, v=ceil(1/2)=1, sum=1)", "observed": "3 (second computed as 0 + 3*1 = 3 instead of 1)"}]}
~~~

### V02

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1 + int(r2 != 0)
0005 |     second = q2 + int(r2 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 4, "quote": "    first = q1 + int(r2 != 0)", "trigger": "a=1, b=0, d=2", "expected": "1", "observed": "0"}]}
~~~

### V03

**Контракт:** Given an integer n in 0..1023, return the sum of the squares of all integers from 1 through n inclusive. The empty sum for n=0 is zero.

Исходный код:

~~~python
0001 | def measure(n):
0002 |     first = 0
0003 |     rest = 1 + sum(k*k for k in range(2, n+1))
0004 |     return first + rest
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 3,
      "quote": "    rest = 1 + sum(k*k for k in range(2, n+1))",
      "trigger": "n = 0",
      "expected": "0",
      "observed": "1"
    }
  ]
}
~~~

### V04

**Контракт:** Given an integer n in 0..1023, return the sum of the squares of all integers from 1 through n inclusive. The empty sum for n=0 is zero.

Исходный код:

~~~python
0001 | def measure(n):
0002 |     first = 0
0003 |     rest = 1 + sum(k*k for k in range(2, n+1))
0004 |     return first + rest
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 3, "quote": "    rest = 1 + sum(k*k for k in range(2, n+1))", "trigger": "n=0 (empty sum case)", "expected": "0", "observed": "1"}]}
~~~

### V05

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1 + int(r2 != 0)
0005 |     second = q2 + int(r1 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### V06

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1 + int(r2 != 0)
0005 |     second = q2 + int(r2 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 4,
      "quote": "    first = q1 + int(r2 != 0)",
      "trigger": "a=4, b=0, d=3",
      "expected": "2",
      "observed": "1"
    }
  ]
}
~~~

### V07

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1
0005 |     second = q2 + 3 * int(r2 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 4, "quote": "first = q1", "trigger": "a=3, b=0, d=2", "expected": "return 2 (u=ceil(3/2)=2, v=ceil(0/2)=0)", "observed": "return 1 (first=floor(3/2)=1; the nonzero remainder r1 is never used to round up)"}, {"line": 5, "quote": "second = q2 + 3 * int(r2 != 0)", "trigger": "a=0, b=1, d=2", "expected": "return 1 (u=ceil(0/2)=0, v=ceil(1/2)=1)", "observed": "return 3 (adds 3 instead of 1 when r2 != 0)"}]}
~~~

### V08

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1
0005 |     second = q2 + 3 * int(r2 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 4,
      "quote": "    first = q1",
      "trigger": "a=1, b=0, d=2",
      "expected": "1",
      "observed": "0"
    },
    {
      "line": 5,
      "quote": "    second = q2 + 3 * int(r2 != 0)",
      "trigger": "a=0, b=1, d=2",
      "expected": "1",
      "observed": "3"
    }
  ]
}
~~~

### V09

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1
0005 |     second = q2 + int(r2 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 4, "quote": "    first = q1", "trigger": "a=1, b=0, d=2 (valid input; a % d != 0)", "expected": "first must be the least u with u*d >= a, i.e. ceil(a/d) = q1 + (r1 != 0). For a=1,d=2, u=1, so the returned sum should be 1.", "observed": "first is assigned q1 only and ignores r1; divmod(1,2) yields q1=0, so the function returns 0 instead of 1."}]}
~~~

### V10

**Контракт:** Given an integer n in 0..1023, return the sum of the squares of all integers from 1 through n inclusive. The empty sum for n=0 is zero.

Исходный код:

~~~python
0001 | def measure(n):
0002 |     first = 0
0003 |     rest = sum(k*k for k in range(2, n+1))
0004 |     return first + rest
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 3,
      "quote": "rest = sum(k*k for k in range(2, n+1))",
      "trigger": "n=1",
      "expected": "1",
      "observed": "0"
    }
  ]
}
~~~

### V11

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1 + int(r2 != 0)
0005 |     second = q2 + int(r1 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{
  "verdict": "UNKNOWN",
  "findings": []
}
~~~

### V12

**Контракт:** Given an integer n in 0..1023, return the sum of the squares of all integers from 1 through n inclusive. The empty sum for n=0 is zero.

Исходный код:

~~~python
0001 | def measure(n):
0002 |     first = int(n > 0)
0003 |     rest = 1 + sum(k*k for k in range(2, n+1))
0004 |     return first + rest
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 3,
      "quote": "    rest = 1 + sum(k*k for k in range(2, n+1))",
      "trigger": "n=0",
      "expected": "0",
      "observed": "1"
    },
    {
      "line": 2,
      "quote": "    first = int(n > 0)",
      "trigger": "n=1",
      "expected": "1",
      "observed": "2"
    },
    {
      "line": 3,
      "quote": "    rest = 1 + sum(k*k for k in range(2, n+1))",
      "trigger": "n=2",
      "expected": "5",
      "observed": "6"
    }
  ]
}
~~~

### V13

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1 + int(r1 != 0)
0005 |     second = q2 + int(r2 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### V14

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1 + int(r1 != 0)
0005 |     second = q2 + int(r1 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 5,
      "quote": "    second = q2 + int(r1 != 0)",
      "trigger": "measure(1, 0, 2)",
      "expected": "1",
      "observed": "2"
    }
  ]
}
~~~

### V15

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1 + int(r1 != 0)
0005 |     second = q2 + int(r2 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### V16

**Контракт:** Given an integer n in 0..1023, return the sum of the squares of all integers from 1 through n inclusive. The empty sum for n=0 is zero.

Исходный код:

~~~python
0001 | def measure(n):
0002 |     first = 0
0003 |     rest = sum(k*k for k in range(2, n+1))
0004 |     return first + rest
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 3, "quote": "    rest = sum(k*k for k in range(2, n+1))", "trigger": "n=1 (or any n >= 1)", "expected": "return 1, i.e. include 1*1 in the sum of squares from 1 through n", "observed": "returns 0 because the range starts at 2, excluding k=1, and first is hardcoded to 0"}]}
~~~

### V17

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1 + int(r1 != 0)
0005 |     second = q2 + int(r1 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 5, "quote": "    second = q2 + int(r1 != 0)", "trigger": "a=0, b=1, d=2", "expected": "u=0 (0*2>=0) and v=1 (1*2>=1), so the sum must be 1; `second` should use `r2`, i.e. q2 + int(r2 != 0) = 1", "observed": "returns 0 because `second` reuses `r1` (which is 0) instead of `r2` (which is 1), yielding second = 0"}]}
~~~

### V18

**Контракт:** Given an integer n in 0..1023, return the sum of the squares of all integers from 1 through n inclusive. The empty sum for n=0 is zero.

Исходный код:

~~~python
0001 | def measure(n):
0002 |     first = int(n > 0)
0003 |     rest = sum(k*k for k in range(2, n+1))
0004 |     return first + rest
~~~

**Ответ системы:**

~~~json
{
  "verdict": "UNKNOWN",
  "findings": []
}
~~~

### V19

**Контракт:** Given an integer n in 0..1023, return the sum of the squares of all integers from 1 through n inclusive. The empty sum for n=0 is zero.

Исходный код:

~~~python
0001 | def measure(n):
0002 |     first = int(n > 0)
0003 |     rest = sum(k*k for k in range(2, n+1))
0004 |     return first + rest
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### V20

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1
0005 |     second = q2 + int(r2 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 4,
      "quote": "    first = q1",
      "trigger": "a=1, b=1, d=2",
      "expected": "2",
      "observed": "1"
    }
  ]
}
~~~

### V21

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately. Only the returned sum is specified.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1 + int(r1 != 0)
0005 |     second = q2 + 3 * int(r2 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 5,
      "quote": "    second = q2 + 3 * int(r2 != 0)",
      "trigger": "a=0, b=1, d=2",
      "expected": "1",
      "observed": "3"
    }
  ]
}
~~~

### V22

**Контракт:** Given an integer n in 0..1023, return the sum of the squares of all integers from 1 through n inclusive. The empty sum for n=0 is zero.

Исходный код:

~~~python
0001 | def measure(n):
0002 |     first = int(n > 0)
0003 |     rest = 1 + sum(k*k for k in range(2, n+1))
0004 |     return first + rest
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 3, "quote": "rest = 1 + sum(k*k for k in range(2, n+1))", "trigger": "n=0", "expected": "0", "observed": "1"}]}
~~~
