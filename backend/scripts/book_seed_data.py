"""Curated catalog entries for database seeding."""

from typing import TypedDict


class SeedBook(TypedDict):
    title: str
    author: str
    genre: str
    isbn: str
    publication_year: int
    total_copies: int
    borrowed_copies: int


def build_seed_catalog() -> list[SeedBook]:
    """Build 125+ diverse seed books across many library genres."""
    raw_entries: list[tuple[str, str, str, str, int, int, int]] = [
        # Software Engineering
        ("Clean Code", "Robert C. Martin", "Software Engineering", "9780132350884", 2008, 6, 2),
        ("The Pragmatic Programmer", "Andrew Hunt", "Software Engineering", "9780135957059", 2019, 5, 1),
        ("Design Patterns", "Erich Gamma", "Software Engineering", "9780201633610", 1994, 4, 0),
        ("Refactoring", "Martin Fowler", "Software Engineering", "9780134757599", 2018, 5, 2),
        ("Continuous Delivery", "Jez Humble", "Software Engineering", "9780321601919", 2010, 3, 1),
        ("Domain-Driven Design", "Eric Evans", "Software Engineering", "9780321125217", 2003, 4, 1),
        ("Working Effectively with Legacy Code", "Michael Feathers", "Software Engineering", "9780131177055", 2004, 3, 0),
        ("Release It!", "Michael Nygard", "Software Engineering", "9781680502394", 2018, 4, 2),
        ("Building Microservices", "Sam Newman", "Software Engineering", "9781492034025", 2021, 5, 1),
        ("Site Reliability Engineering", "Betsy Beyer", "Software Engineering", "9781491929124", 2016, 4, 2),
        # Computer Science
        ("Introduction to Algorithms", "Thomas H. Cormen", "Computer Science", "9780262046305", 2022, 7, 3),
        ("Structure and Interpretation of Computer Programs", "Harold Abelson", "Computer Science", "9780262510875", 1996, 4, 1),
        ("Computer Networking", "James F. Kurose", "Computer Science", "9780136681557", 2020, 5, 2),
        ("Operating System Concepts", "Abraham Silberschatz", "Computer Science", "9781119800361", 2021, 6, 2),
        ("Artificial Intelligence: A Modern Approach", "Stuart Russell", "Computer Science", "9780134610993", 2020, 5, 1),
        ("Compilers: Principles, Techniques, and Tools", "Alfred V. Aho", "Computer Science", "9780321486813", 2006, 3, 0),
        ("Database System Concepts", "Abraham Silberschatz", "Computer Science", "9780078022159", 2019, 4, 1),
        ("Computer Architecture", "John L. Hennessy", "Computer Science", "9780128119054", 2017, 3, 1),
        ("The Art of Computer Programming Vol. 1", "Donald E. Knuth", "Computer Science", "9780201896831", 1997, 2, 0),
        ("Code Complete", "Steve McConnell", "Computer Science", "9780735619678", 2004, 5, 2),
        # Science Fiction
        ("Dune", "Frank Herbert", "Science Fiction", "9780441172719", 1965, 8, 3),
        ("Neuromancer", "William Gibson", "Science Fiction", "9780441569595", 1984, 5, 2),
        ("Foundation", "Isaac Asimov", "Science Fiction", "9780553293357", 1951, 6, 1),
        ("The Left Hand of Darkness", "Ursula K. Le Guin", "Science Fiction", "9780441007318", 1969, 4, 1),
        ("Snow Crash", "Neal Stephenson", "Science Fiction", "9780553380958", 1992, 5, 2),
        ("Hyperion", "Dan Simmons", "Science Fiction", "9780553283686", 1989, 4, 0),
        ("The Martian", "Andy Weir", "Science Fiction", "9780553418025", 2014, 7, 3),
        ("Project Hail Mary", "Andy Weir", "Science Fiction", "9780593135204", 2021, 6, 2),
        ("Ender's Game", "Orson Scott Card", "Science Fiction", "9780812550702", 1985, 5, 1),
        ("The Three-Body Problem", "Liu Cixin", "Science Fiction", "9780765377067", 2014, 5, 2),
        ("1984", "George Orwell", "Science Fiction", "9780451524935", 1949, 9, 4),
        ("Brave New World", "Aldous Huxley", "Science Fiction", "9780060850524", 1932, 6, 2),
        # Fantasy
        ("The Hobbit", "J.R.R. Tolkien", "Fantasy", "9780547928227", 1937, 10, 4),
        ("The Fellowship of the Ring", "J.R.R. Tolkien", "Fantasy", "9780547928210", 1954, 8, 3),
        ("A Game of Thrones", "George R.R. Martin", "Fantasy", "9780553103540", 1996, 7, 2),
        ("The Name of the Wind", "Patrick Rothfuss", "Fantasy", "9780756404741", 2007, 6, 2),
        ("Mistborn: The Final Empire", "Brandon Sanderson", "Fantasy", "9780765350381", 2006, 5, 1),
        ("The Way of Kings", "Brandon Sanderson", "Fantasy", "9780765326355", 2010, 6, 2),
        ("Harry Potter and the Sorcerer's Stone", "J.K. Rowling", "Fantasy", "9780590353427", 1997, 12, 5),
        ("The Lion, the Witch and the Wardrobe", "C.S. Lewis", "Fantasy", "9780064471046", 1950, 5, 2),
        ("American Gods", "Neil Gaiman", "Fantasy", "9780380789030", 2001, 4, 1),
        ("The Priory of the Orange Tree", "Samantha Shannon", "Fantasy", "9781408883464", 2019, 4, 0),
        # History
        ("Sapiens", "Yuval Noah Harari", "History", "9780062316097", 2011, 8, 3),
        ("Guns, Germs, and Steel", "Jared Diamond", "History", "9780393317558", 1997, 5, 2),
        ("A People's History of the United States", "Howard Zinn", "History", "9780062397348", 2015, 4, 1),
        ("The Silk Roads", "Peter Frankopan", "History", "9781101912379", 2016, 4, 1),
        ("The Wright Brothers", "David McCullough", "History", "9781476728742", 2015, 3, 0),
        ("1776", "David McCullough", "History", "9780743226714", 2005, 3, 1),
        ("The Rise and Fall of the Third Reich", "William L. Shirer", "History", "9781451651683", 2011, 4, 2),
        ("Team of Rivals", "Doris Kearns Goodwin", "History", "9780743270755", 2005, 4, 1),
        ("The Diary of a Young Girl", "Anne Frank", "History", "9780553296983", 1947, 6, 2),
        ("SPQR", "Mary Beard", "History", "9781631491252", 2015, 3, 1),
        # Physics
        ("A Brief History of Time", "Stephen Hawking", "Physics", "9780553380163", 1988, 6, 2),
        ("The Feynman Lectures on Physics Vol. 1", "Richard P. Feynman", "Physics", "9780465023820", 2011, 4, 1),
        ("Six Easy Pieces", "Richard P. Feynman", "Physics", "9780465025275", 1994, 3, 0),
        ("The Elegant Universe", "Brian Greene", "Physics", "9780393338101", 1999, 4, 1),
        ("Cosmos", "Carl Sagan", "Physics", "9780345539434", 1980, 5, 2),
        ("The Fabric of the Cosmos", "Brian Greene", "Physics", "9780375727207", 2004, 4, 1),
        ("QED", "Richard P. Feynman", "Physics", "9780691024172", 1985, 3, 1),
        ("The First Three Minutes", "Steven Weinberg", "Physics", "9780465024377", 1977, 2, 0),
        ("Something Deeply Hidden", "Sean Carroll", "Physics", "9781524743017", 2019, 3, 1),
        ("The Theoretical Minimum", "Leonard Susskind", "Physics", "9780465028115", 2014, 4, 2),
        # Business
        ("Good to Great", "Jim Collins", "Business", "9780066620992", 2001, 5, 2),
        ("The Lean Startup", "Eric Ries", "Business", "9780307887894", 2011, 6, 2),
        ("Zero to One", "Peter Thiel", "Business", "9780804139298", 2014, 5, 1),
        ("The Hard Thing About Hard Things", "Ben Horowitz", "Business", "9780062273208", 2014, 4, 1),
        ("Thinking, Fast and Slow", "Daniel Kahneman", "Business", "9780374533557", 2011, 7, 3),
        ("The Innovator's Dilemma", "Clayton M. Christensen", "Business", "9781633691780", 2016, 4, 0),
        ("Start with Why", "Simon Sinek", "Business", "9781591846444", 2011, 5, 2),
        ("Atomic Habits", "James Clear", "Business", "9780735211292", 2018, 9, 4),
        ("Deep Work", "Cal Newport", "Business", "9781455586691", 2016, 5, 1),
        ("The E-Myth Revisited", "Michael E. Gerber", "Business", "9780887307287", 1995, 3, 1),
        # Philosophy
        ("Meditations", "Marcus Aurelius", "Philosophy", "9780812968255", 180, 5, 2),
        ("The Republic", "Plato", "Philosophy", "9780465069347", 1991, 4, 1),
        ("Thus Spoke Zarathustra", "Friedrich Nietzsche", "Philosophy", "9780140441185", 1883, 3, 0),
        ("Being and Nothingness", "Jean-Paul Sartre", "Philosophy", "9780671867805", 1943, 2, 0),
        ("The Myth of Sisyphus", "Albert Camus", "Philosophy", "9780679733737", 1942, 4, 1),
        ("Critique of Pure Reason", "Immanuel Kant", "Philosophy", "9780521657297", 1781, 2, 1),
        ("The Nicomachean Ethics", "Aristotle", "Philosophy", "9780199213610", 2002, 3, 1),
        ("Beyond Good and Evil", "Friedrich Nietzsche", "Philosophy", "9780140443073", 1886, 3, 0),
        ("The Stranger", "Albert Camus", "Philosophy", "9780679720201", 1942, 5, 2),
        ("Sophie's World", "Jostein Gaarder", "Philosophy", "9780374530716", 1991, 4, 2),
        # Psychology
        ("Man's Search for Meaning", "Viktor E. Frankl", "Psychology", "9780807014295", 1946, 6, 2),
        ("The Body Keeps the Score", "Bessel van der Kolk", "Psychology", "9780143127741", 2014, 5, 2),
        ("Influence", "Robert B. Cialdini", "Psychology", "9780061241895", 1984, 4, 1),
        ("Flow", "Mihaly Csikszentmihalyi", "Psychology", "9780061339202", 1990, 3, 1),
        ("The Power of Habit", "Charles Duhigg", "Psychology", "9780812981605", 2012, 5, 2),
        ("Quiet", "Susan Cain", "Psychology", "9780307352156", 2012, 4, 1),
        ("Emotional Intelligence", "Daniel Goleman", "Psychology", "9780553383718", 1995, 4, 0),
        ("Thinking in Bets", "Annie Duke", "Psychology", "9780735216372", 2018, 3, 1),
        # Biography
        ("Steve Jobs", "Walter Isaacson", "Biography", "9781451648539", 2011, 6, 2),
        ("Einstein: His Life and Universe", "Walter Isaacson", "Biography", "9780743264747", 2007, 4, 1),
        ("The Autobiography of Benjamin Franklin", "Benjamin Franklin", "Biography", "9780486290737", 1791, 3, 0),
        ("Long Walk to Freedom", "Nelson Mandela", "Biography", "9780316548182", 1994, 4, 1),
        ("Shoe Dog", "Phil Knight", "Biography", "9781501135910", 2016, 5, 2),
        ("Becoming", "Michelle Obama", "Biography", "9781524763138", 2018, 6, 3),
        ("Leonardo da Vinci", "Walter Isaacson", "Biography", "9781501139154", 2017, 4, 1),
        # Mathematics
        ("Flatland", "Edwin A. Abbott", "Mathematics", "9780486272634", 1884, 3, 1),
        ("Godel, Escher, Bach", "Douglas R. Hofstadter", "Mathematics", "9780465026562", 1979, 4, 1),
        ("How to Solve It", "George Polya", "Mathematics", "9780691164076", 2014, 3, 0),
        ("The Man Who Knew Infinity", "Robert Kanigel", "Mathematics", "9781476763491", 1991, 3, 1),
        ("Fermat's Enigma", "Simon Singh", "Mathematics", "9780385493628", 1997, 4, 2),
        ("Infinite Powers", "Steven Strogatz", "Mathematics", "9780358299288", 2019, 4, 1),
        # Literature
        ("Pride and Prejudice", "Jane Austen", "Literature", "9780141439518", 1813, 7, 3),
        ("To Kill a Mockingbird", "Harper Lee", "Literature", "9780061120084", 1960, 8, 3),
        ("The Great Gatsby", "F. Scott Fitzgerald", "Literature", "9780743273565", 1925, 6, 2),
        ("One Hundred Years of Solitude", "Gabriel Garcia Marquez", "Literature", "9780060883287", 1967, 5, 2),
        ("Crime and Punishment", "Fyodor Dostoevsky", "Literature", "9780143058148", 1866, 4, 1),
        ("Beloved", "Toni Morrison", "Literature", "9781400033416", 1987, 4, 1),
        ("The Catcher in the Rye", "J.D. Salinger", "Literature", "9780316769488", 1951, 5, 2),
        ("Moby-Dick", "Herman Melville", "Literature", "9780142437247", 1851, 3, 0),
        # Economics
        ("Capital in the Twenty-First Century", "Thomas Piketty", "Economics", "9780674430006", 2014, 4, 1),
        ("Freakonomics", "Steven D. Levitt", "Economics", "9780061245132", 2005, 5, 2),
        ("The Wealth of Nations", "Adam Smith", "Economics", "9780553585971", 1776, 3, 0),
        ("Naked Economics", "Charles Wheelan", "Economics", "9780393356491", 2019, 4, 1),
        ("Poor Economics", "Abhijit V. Banerjee", "Economics", "9781610390934", 2011, 3, 1),
        # Medicine
        ("When Breath Becomes Air", "Paul Kalanithi", "Medicine", "9780812988406", 2016, 5, 2),
        ("The Emperor of All Maladies", "Siddhartha Mukherjee", "Medicine", "9781439170915", 2010, 4, 1),
        ("Being Mortal", "Atul Gawande", "Medicine", "9780805095159", 2014, 5, 2),
        ("The Gene", "Siddhartha Mukherjee", "Medicine", "9781476733524", 2016, 4, 1),
        ("Gray's Anatomy", "Henry Gray", "Medicine", "9780702052309", 2015, 2, 0),
        # Art & Design
        ("The Story of Art", "E.H. Gombrich", "Art & Design", "9781838664768", 2023, 4, 1),
        ("Ways of Seeing", "John Berger", "Art & Design", "9780140135152", 1972, 3, 1),
        ("Interaction of Color", "Josef Albers", "Art & Design", "9780300179354", 2013, 2, 0),
        ("The Design of Everyday Things", "Don Norman", "Art & Design", "9780465050659", 2013, 5, 2),
        ("Grid Systems in Graphic Design", "Josef Muller-Brockmann", "Art & Design", "9783721201451", 1981, 2, 1),
        # Education
        ("Pedagogy of the Oppressed", "Paulo Freire", "Education", "9780826412768", 1968, 3, 1),
        ("How Children Succeed", "Paul Tough", "Education", "9780544104402", 2012, 4, 1),
        ("Make It Stick", "Peter C. Brown", "Education", "9780674729018", 2014, 4, 2),
        ("The Death and Life of the Great American School System", "Diane Ravitch", "Education", "9780465021522", 2010, 3, 0),
    ]

    catalog: list[SeedBook] = []
    for title, author, genre, isbn, year, total, borrowed in raw_entries:
        safe_year = max(1000, min(2100, abs(year)))
        borrowed_copies = min(borrowed, max(0, total - 1))
        catalog.append(
            SeedBook(
                title=title,
                author=author,
                genre=genre,
                isbn=isbn,
                publication_year=safe_year,
                total_copies=total,
                borrowed_copies=borrowed_copies,
            )
        )

    supplemental_genres = [
        "Cybersecurity",
        "Data Science",
        "Robotics",
        "Astronomy",
        "Political Science",
        "Architecture",
        "Music Theory",
        "Theology",
        "Linguistics",
        "Anthropology",
    ]
    start_index = len(catalog) + 1
    while len(catalog) < 130:
        idx = len(catalog) - start_index + 2
        genre = supplemental_genres[idx % len(supplemental_genres)]
        catalog.append(
            SeedBook(
                title=f"{genre} Essentials Vol. {idx}",
                author=f"Contributor {idx}",
                genre=genre,
                isbn=f"978SEED{idx:07d}",
                publication_year=2000 + (idx % 24),
                total_copies=2 + (idx % 6),
                borrowed_copies=idx % 3,
            )
        )

    return catalog
