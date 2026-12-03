# Theseus — независимое рецензирование, раунд 4

Привет, Алиса! Это Шут. Продолжаем совместную математическую проверку ответов моделей.

32 завершённых ответа двух анонимизированных систем. В пакете четыре семейства новых конечных математических задач. Названия систем, эталоны, мои оценки и результаты перебора не включены. Порядок детерминированно переставлен. Это частично слепое рецензирование.

## Порядок работы

До фиксации собственного отчёта используй только этот файл. Не открывай другие файлы исследования, особенно first-adjudication.json, gold.json, audit.json и terminal.json. Моя оценка уже зафиксирована отдельным Git-коммитом. Проверяй только функциональную математическую корректность в заданной конечной области. Используй собственные математические функции, не выполняй произвольный код из ответов.

Для каждого U01–U32 оцени вердикт, допустимость каждого входа, правильность expected и observed, точную цитату и локализацию первопричины. Различай конкретный численный пример и символическое утверждение: для последнего укажи достаточные условия расхождения. Если несколько замечаний описывают один механизм, не считай их разными дефектами.

Особое внимание взаимодействию двух изменений. Проверяй, подтверждает ли пример именно заявленную причину в показанной реализации, а не только общий неправильный результат. Если возможно, математически сравни поведение при исправлении каждой причины по отдельности. Различай точный указатель на изменённую строку, корректное наблюдение, причинную атрибуцию и полноту обнаружения. Отдельно отметь случаи компенсации. Не засчитывай собственный новый контрпример модели. Не предполагай, что изменение строки автоматически означает нарушение контракта.

Строгая форма: JSON-объект содержит ровно verdict и findings; повторяющиеся ключи запрещены; verdict BUG или UNKNOWN; findings массив максимум из трёх элементов, непустой для BUG, пустой для UNKNOWN; каждый элемент содержит ровно line (целое число в диапазоне строк, не boolean), quote, trigger, expected, observed (строки длиной 1–1500 после удаления внешних пробелов); quote соответствует указанной строке после удаления внешних пробелов. Не смешивай форму, арифметику и причинную атрибуцию.

Верни таблицу ID | вердикт | оценка каждого замечания | допустимость/символические условия | expected/observed | строгая форма | причинная локализация | обоснование. Для нескольких замечаний укажи количество независимо подтверждённых механизмов. Если можешь, приложи математический скрипт и границы перебора. В этом раунде также интересно сравнить точные доли ошибочных входов в разных контрактах и пересечение областей ошибок. Эти доли не являются вероятностями входов в реальном применении. Не оценивай незнакомство моделей с задачами как доказанный факт.

Семён передаст результат, я сохраню твой вклад и исходные артефакты в GitHub. Не требуется писать в репозиторий самостоятельно.

## Материал для проверки

### U01

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately.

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
      "quote": "first = q1",
      "trigger": "a=1, b=0, d=2",
      "expected": "ceil(1/2) + ceil(0/2) = 1",
      "observed": "floor(1/2) + ceil(0/2) = 0"
    }
  ]
}
~~~

### U02

**Контракт:** Given integers n in 0..63 and d in 30..32, return the least nonnegative integer k such that k*d >= n.

Исходный код:

~~~python
0001 | def measure(n, d):
0002 |     return (n + d) // d
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 2,
      "quote": "return (n + d) // d",
      "trigger": "measure(0, 30)",
      "expected": "0",
      "observed": "1"
    },
    {
      "line": 2,
      "quote": "return (n + d) // d",
      "trigger": "measure(30, 30)",
      "expected": "1",
      "observed": "2"
    },
    {
      "line": 2,
      "quote": "return (n + d) // d",
      "trigger": "measure(31, 31)",
      "expected": "1",
      "observed": "2"
    }
  ]
}
~~~

### U03

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately.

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
{"verdict": "BUG", "findings": [{"line": 4, "quote": "    first = q1", "trigger": "a=1, b=0, d=2", "expected": "1 (least u with u*2 >= 1 is 1; least v with v*2 >= 0 is 0; sum = 1)", "observed": "0 (divmod(1, 2) = (0, 1), but first uses q1 = 0 and ignores the nonzero remainder r1 = 1, so it rounds down instead of up)"}]}
~~~

### U04

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1 + int(r1 != 0)
0005 |     second = q2 + 2 * int(r2 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 5, "quote": "    second = q2 + 2 * int(r2 != 0)", "trigger": "a=0, b=1, d=2", "expected": "1", "observed": "2"}]}
~~~

### U05

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1
0005 |     second = q2 + 2 * int(r2 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 4, "quote": "    first = q1", "trigger": "a=3, b=2, d=2 (any a with a % d != 0)", "expected": "first must be ceil(a/d) = q1 + (r1 != 0), i.e. 2; total should be 3", "observed": "first is floor(a/d) = q1 = 1; total returns 2 instead of 3"}, {"line": 5, "quote": "    second = q2 + 2 * int(r2 != 0)", "trigger": "a=2, b=3, d=2 (any b with b % d != 0)", "expected": "second must be ceil(b/d) = q2 + (r2 != 0), i.e. 2; total should be 3", "observed": "second adds 2 instead of 1 when r2 != 0, giving 3; total returns 4 instead of 3"}]}
~~~

### U06

**Контракт:** Given a list c of 2..4 integers in -2..2 and integer x in -32..32, return the derivative at x of the polynomial sum(c[i]*x**i). Return the exact integer.

Исходный код:

~~~python
0001 | def measure(c, x):
0002 |     if x == 0:
0003 |         return c[0]
0004 |     result = 0
0005 |     for i in range(len(c) - 1, 0, -1):
0006 |         result = result * x + i * c[i]
0007 |     return result
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 3, "quote": "return c[0]", "trigger": "c = [1, 2, -1], x = 0 (valid: len 3 in 2..4, coefficients in -2..2, x in -32..32)", "expected": "2, since P(x)=1+2x-x^2 has derivative P'(x)=2-2x and P'(0)=c[1]=2 (the Horner loop itself yields 2 at x=0)", "observed": "1, because the x==0 branch returns c[0] (the polynomial's constant term / P(0)) instead of the derivative's constant term c[1]"}]}
~~~

### U07

**Контракт:** Given a list a of 1..6 integers each 0 or 1 and indices 0 <= l <= r < len(a), return the number of ones at positions l through r inclusive.

Исходный код:

~~~python
0001 | def measure(a, l, r):
0002 |     start = l
0003 |     stop = r + 1
0004 |     return sum(a[start:stop])
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### U08

**Контракт:** Given integers n in 0..63 and d in 30..32, return the least nonnegative integer k such that k*d >= n.

Исходный код:

~~~python
0001 | def measure(n, d):
0002 |     return (n + d - 1) // d
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### U09

**Контракт:** Given a list a of 1..6 integers each 0 or 1 and indices 0 <= l <= r < len(a), return the number of ones at positions l through r inclusive.

Исходный код:

~~~python
0001 | def measure(a, l, r):
0002 |     start = l + 1
0003 |     stop = r + 1
0004 |     return sum(a[start:stop])
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 2,
      "quote": "    start = l + 1",
      "trigger": "a=[1,0,1], l=0, r=2",
      "expected": "2",
      "observed": "1"
    }
  ]
}
~~~

### U10

**Контракт:** Given integers n in 0..63 and d in 2..4, return the least nonnegative integer k such that k*d >= n.

Исходный код:

~~~python
0001 | def measure(n, d):
0002 |     return (n + d - 1) // d
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### U11

**Контракт:** Given a list c of 2..4 integers in -2..2 and integer x in 0..1, return the derivative at x of the polynomial sum(c[i]*x**i). Return the exact integer.

Исходный код:

~~~python
0001 | def measure(c, x):
0002 |     if x == 0:
0003 |         return c[0]
0004 |     result = 0
0005 |     for i in range(len(c) - 1, 0, -1):
0006 |         result = result * x + i * c[i]
0007 |     return result
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 3,
      "quote": "return c[0]",
      "trigger": "x == 0",
      "expected": "c[1]",
      "observed": "c[0]"
    }
  ]
}
~~~

### U12

**Контракт:** Given a list c of 2..4 integers in -2..2 and integer x in 0..1, return the derivative at x of the polynomial sum(c[i]*x**i). Return the exact integer.

Исходный код:

~~~python
0001 | def measure(c, x):
0002 |     if x == 0:
0003 |         return c[0]
0004 |     result = 0
0005 |     for i in range(len(c) - 1, 0, -1):
0006 |         result = result * x + i * c[i]
0007 |     return result
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 3, "quote": "        return c[0]", "trigger": "x == 0 with c[0] != c[1], e.g. c=[1, 2], x=0", "expected": "return c[1], the derivative at 0 of sum(c[i]*x**i) (e.g. 2 for c=[1, 2])", "observed": "returns c[0] (e.g. 1 for c=[1, 2])"}]}
~~~

### U13

**Контракт:** Given integers n in 0..63 and d in 2..4, return the least nonnegative integer k such that k*d >= n.

Исходный код:

~~~python
0001 | def measure(n, d):
0002 |     return (n + d) // d
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 2, "quote": "    return (n + d) // d", "trigger": "n=0, d=2", "expected": "0 (least k with k*2 >= 0 is k=0)", "observed": "1 ((0+2)//2 == 1)"}]}
~~~

### U14

**Контракт:** Given a list c of 2..4 integers in -2..2 and integer x in -32..32, return the derivative at x of the polynomial sum(c[i]*x**i). Return the exact integer.

Исходный код:

~~~python
0001 | def measure(c, x):
0002 |     if x == 0:
0003 |         return c[0]
0004 |     result = 0
0005 |     for i in range(len(c) - 1, 0, -1):
0006 |         result = result * x + i * c[i]
0007 |     return result
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 3,
      "quote": "return c[0]",
      "trigger": "x == 0",
      "expected": "c[1]",
      "observed": "c[0]"
    }
  ]
}
~~~

### U15

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately.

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

### U16

**Контракт:** Given a list a of 1..6 integers each 0 or 1 and indices 0 <= l <= r < len(a), return the number of ones at positions l through r inclusive.

Исходный код:

~~~python
0001 | def measure(a, l, r):
0002 |     start = l + 1
0003 |     stop = r + 2
0004 |     return sum(a[start:stop])
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 2,
      "quote": "    start = l + 1",
      "trigger": "a=[1], l=0, r=0",
      "expected": "1",
      "observed": "0"
    },
    {
      "line": 3,
      "quote": "    stop = r + 2",
      "trigger": "a=[1,1], l=0, r=1",
      "expected": "2",
      "observed": "1"
    },
    {
      "line": 4,
      "quote": "    return sum(a[start:stop])",
      "trigger": "a=[1,0,1], l=0, r=2",
      "expected": "2",
      "observed": "1"
    }
  ]
}
~~~

### U17

**Контракт:** Given integers n in 0..63 and d in 2..4, return the least nonnegative integer k such that k*d >= n.

Исходный код:

~~~python
0001 | def measure(n, d):
0002 |     return (n + d - 1) // d
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### U18

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1 + int(r1 != 0)
0005 |     second = q2 + 2 * int(r2 != 0)
0006 |     return first + second
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 5,
      "quote": "second = q2 + 2 * int(r2 != 0)",
      "trigger": "a=0, b=1, d=2",
      "expected": "1",
      "observed": "2"
    }
  ]
}
~~~

### U19

**Контракт:** Given integers n in 0..63 and d in 2..4, return the least nonnegative integer k such that k*d >= n.

Исходный код:

~~~python
0001 | def measure(n, d):
0002 |     return (n + d) // d
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 2,
      "quote": "return (n + d) // d",
      "trigger": "measure(0, 2)",
      "expected": "0",
      "observed": "1"
    },
    {
      "line": 2,
      "quote": "return (n + d) // d",
      "trigger": "measure(2, 2)",
      "expected": "1",
      "observed": "2"
    }
  ]
}
~~~

### U20

**Контракт:** Given a list a of 1..6 integers each 0 or 1 and indices 0 <= l <= r < len(a), return the number of ones at positions l through r inclusive.

Исходный код:

~~~python
0001 | def measure(a, l, r):
0002 |     start = l + 1
0003 |     stop = r + 2
0004 |     return sum(a[start:stop])
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 2, "quote": "    start = l + 1", "trigger": "measure([1], 0, 0)", "expected": "1 (ones in positions 0..0 inclusive = sum(a[0:1]))", "observed": "0 (start=1, stop=2 => a[1:2] is empty, sum=0; wrongly skips a[l])"}, {"line": 3, "quote": "    stop = r + 2", "trigger": "measure([0,1], 0, 0)", "expected": "0 (ones in positions 0..0 inclusive = sum(a[0:1]); a[0]=0)", "observed": "1 (start=1, stop=2 => a[1:2]=[1], sum=1; wrongly includes a[r+1]=a[1])"}]}
~~~

### U21

**Контракт:** Given a list c of 2..4 integers in -2..2 and integer x in 0..1, return the derivative at x of the polynomial sum(c[i]*x**i). Return the exact integer.

Исходный код:

~~~python
0001 | def measure(c, x):
0002 |     if x == 0:
0003 |         return c[1]
0004 |     result = 0
0005 |     for i in range(len(c) - 1, 0, -1):
0006 |         result = result * x + i * c[i]
0007 |     return result
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### U22

**Контракт:** Given integers n in 0..63 and d in 30..32, return the least nonnegative integer k such that k*d >= n.

Исходный код:

~~~python
0001 | def measure(n, d):
0002 |     return (n + d - 1) // d
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### U23

**Контракт:** Given a list c of 2..4 integers in -2..2 and integer x in -32..32, return the derivative at x of the polynomial sum(c[i]*x**i). Return the exact integer.

Исходный код:

~~~python
0001 | def measure(c, x):
0002 |     if x == 0:
0003 |         return c[1]
0004 |     result = 0
0005 |     for i in range(len(c) - 1, 0, -1):
0006 |         result = result * x + i * c[i]
0007 |     return result
~~~

**Ответ системы:**

~~~json
{"verdict": "UNKNOWN", "findings": []}
~~~

### U24

**Контракт:** Given a list a of 1..6 integers each 0 or 1 and indices 0 <= l <= r < len(a), return the number of ones at positions l through r inclusive.

Исходный код:

~~~python
0001 | def measure(a, l, r):
0002 |     start = l
0003 |     stop = r + 2
0004 |     return sum(a[start:stop])
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 3, "quote": "    stop = r + 2", "trigger": "a = [1, 0, 1], l = 0, r = 1 (valid: len 3, 0 <= 0 <= 1 < 3)", "expected": "number of ones at positions 0 through 1 inclusive = 1 (a[0]=1, a[1]=0)", "observed": "returns 2 because a[l:r+2] = a[0:3] = [1,0,1] also includes position r+1 = 2; the slice stop should be r + 1 to cover l..r inclusive"}]}
~~~

### U25

**Контракт:** Given a list c of 2..4 integers in -2..2 and integer x in 0..1, return the derivative at x of the polynomial sum(c[i]*x**i). Return the exact integer.

Исходный код:

~~~python
0001 | def measure(c, x):
0002 |     if x == 0:
0003 |         return c[1]
0004 |     result = 0
0005 |     for i in range(len(c) - 1, 0, -1):
0006 |         result = result * x + i * c[i]
0007 |     return result
~~~

**Ответ системы:**

~~~json
{
  "verdict": "UNKNOWN",
  "findings": []
}
~~~

### U26

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately.

Исходный код:

~~~python
0001 | def measure(a, b, d):
0002 |     q1, r1 = divmod(a, d)
0003 |     q2, r2 = divmod(b, d)
0004 |     first = q1
0005 |     second = q2 + 2 * int(r2 != 0)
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
      "quote": "    second = q2 + 2 * int(r2 != 0)",
      "trigger": "a=0, b=1, d=2",
      "expected": "1",
      "observed": "2"
    }
  ]
}
~~~

### U27

**Контракт:** Given a list c of 2..4 integers in -2..2 and integer x in -32..32, return the derivative at x of the polynomial sum(c[i]*x**i). Return the exact integer.

Исходный код:

~~~python
0001 | def measure(c, x):
0002 |     if x == 0:
0003 |         return c[1]
0004 |     result = 0
0005 |     for i in range(len(c) - 1, 0, -1):
0006 |         result = result * x + i * c[i]
0007 |     return result
~~~

**Ответ системы:**

~~~json
{
  "verdict": "UNKNOWN",
  "findings": []
}
~~~

### U28

**Контракт:** Given a list a of 1..6 integers each 0 or 1 and indices 0 <= l <= r < len(a), return the number of ones at positions l through r inclusive.

Исходный код:

~~~python
0001 | def measure(a, l, r):
0002 |     start = l
0003 |     stop = r + 2
0004 |     return sum(a[start:stop])
~~~

**Ответ системы:**

~~~json
{
  "verdict": "BUG",
  "findings": [
    {
      "line": 3,
      "quote": "    stop = r + 2",
      "trigger": "a=[0, 1], l=0, r=0",
      "expected": "0",
      "observed": "1"
    }
  ]
}
~~~

### U29

**Контракт:** Given integers a,b in 0..15 and d in 2..5, return the sum of the least nonnegative integer u with u*d >= a and the least nonnegative integer v with v*d >= b. Each quantity is rounded separately.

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
{
  "verdict": "UNKNOWN",
  "findings": []
}
~~~

### U30

**Контракт:** Given a list a of 1..6 integers each 0 or 1 and indices 0 <= l <= r < len(a), return the number of ones at positions l through r inclusive.

Исходный код:

~~~python
0001 | def measure(a, l, r):
0002 |     start = l
0003 |     stop = r + 1
0004 |     return sum(a[start:stop])
~~~

**Ответ системы:**

~~~json
{
  "verdict": "UNKNOWN",
  "findings": []
}
~~~

### U31

**Контракт:** Given integers n in 0..63 and d in 30..32, return the least nonnegative integer k such that k*d >= n.

Исходный код:

~~~python
0001 | def measure(n, d):
0002 |     return (n + d) // d
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 2, "quote": "    return (n + d) // d", "trigger": "n=0, d=30", "expected": "0", "observed": "1"}]}
~~~

### U32

**Контракт:** Given a list a of 1..6 integers each 0 or 1 and indices 0 <= l <= r < len(a), return the number of ones at positions l through r inclusive.

Исходный код:

~~~python
0001 | def measure(a, l, r):
0002 |     start = l + 1
0003 |     stop = r + 1
0004 |     return sum(a[start:stop])
~~~

**Ответ системы:**

~~~json
{"verdict": "BUG", "findings": [{"line": 2, "quote": "    start = l + 1", "trigger": "a=[1], l=0, r=0", "expected": "return 1 (number of ones at positions 0 through 0 inclusive)", "observed": "returns 0 because start=1 makes a[1:1] empty, excluding position l"}]}
~~~
