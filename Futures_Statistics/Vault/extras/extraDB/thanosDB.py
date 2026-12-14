from Futures_Statistics.secrets_config import SECRETS
import time

import networkx as nx
import matplotlib.pyplot as plt
import pymysql.cursors

host = SECRETS["UOA_MOVIES_DB_HOST"]
user = 'actor'
password = SECRETS["UOA_MOVIES_DB_PASSWORD"]
database = 'movies'


# Connect to the database


# Function to connect to the MySQL server
def connect_to_mysql(host=host, user=user, password=password, database=database):
    connection = pymysql.connect(
        host=host,
        user=user,
        password=password,
        database=database,
        cursorclass=pymysql.cursors.DictCursor
    )
    #con = pymysql.connect(host='127.0.0.1', port=3306, user='actor', passwd=SECRETS["UOA_MOVIES_DB_PASSWORD"], db='movies')  # update with your settings
    return connection


# Function to run a query
def run_query(connection, query, params=None):
    with connection.cursor() as cursor:
        cursor.execute(query, params)
        result = cursor.fetchall()
    connection.commit()
    return result


def uPdAtErAnK(x, y, z):
    if not ((x >= 0 and x <= 10) and (y >= 0 and y <= 10)):
        return "error"
    connection = connect_to_mysql(host, user, password, database)
    try:
        #check if movie exists:
        q = "SELECT * FROM movie WHERE title = %s"
        params = (z,)
        result = run_query(connection, q, params)

        if result:
            # First check if movie has rank

            q = "SELECT movie.rank FROM movie WHERE title = %s"

            params = (z,)
            rank = run_query(connection, q, params)


            if not rank:
                avg = (x + y) / 2
                q = "UPDATE movie SET movie.rank = %s WHERE title = %s"
                params = (avg, z,)
                run_query(connection, q, params)
                return "ok"
            else:
                rank = rank[0]['rank']

                avg = (x + y + rank) / 3
                print(avg)
                q = "UPDATE movie SET movie.rank = %s WHERE title = %s"
                params = (avg, z,)
                run_query(connection, q, params)
                return "ok"
        else:
            return "error, movie doesnt exist"

    except Exception as e:
        return "error:"+str(e)
    finally:
        connection.close()


def get_actor_genres(actor_id, connection):
    # Query to fetch genres for a specific actor
    query = f"""
        SELECT DISTINCT g.genre_id, g.genre_name
        FROM genre g, movie_has_genre mhg, role r
        WHERE g.genre_id = mhg.genre_id
          AND mhg.movie_id = r.movie_id
          AND r.actor_id = %s
    """
    params = (actor_id,)
    return run_query(connection, query, params)


def actor_pairs(actor_id):
    connection = connect_to_mysql(host, user, password, database)
    try:
        # Get genres for the specified actor
        actor_genres = get_actor_genres(actor_id, connection)

        # Find actor pairs based on the specified conditions
        actor_pairs = []

        for genre in actor_genres:
            genre_id = genre['genre_id']

            # Fetch other actors who have acted in the same genre but different from actor_id
            query = f"""
                SELECT DISTINCT r.actor_id
                FROM role r, movie_has_genre mhg
                WHERE r.movie_id = mhg.movie_id
                  AND mhg.genre_id = %s
                  AND r.actor_id != %s
            """
            params = (genre_id, actor_id)
            other_actors = run_query(connection, query, params)

            # Count the number of different genres each pair has acted together
            genre_count = {}
            for other_actor in other_actors:
                other_actor_id = other_actor['actor_id']

                # Fetch genres for the other actor
                other_actor_genres = get_actor_genres(other_actor_id, connection)

                # Count genres in a set to ensure uniqueness
                genre_set = set()
                for genre in other_actor_genres:
                    genre_set.add(genre['genre_id'])

                # If they have acted together in at least seven different genres
                if len(genre_set) >= 7:
                    actor_pairs.append((actor_id, other_actor_id))

        # Return the actor pairs that meet the criteria
        return actor_pairs

    except pymysql.MySQLError as e:
        print(f"MySQL Error: {e}")
        return []
def main1():
    try:
        # Define a query
        connection = connect_to_mysql(host, user, password, database)
        query = "SELECT * FROM movie WHERE title = 'Star Wars'"
        #params = (10,)

        # Run the query
        result = run_query(connection, query, None)

        # Print the result
        for row in result:
            print(row)

    finally:
        # Close the connection
        connection.close()

def main3():
    try:
        # Define a query
        connection = connect_to_mysql(host, user, password, database)
        query = "SELECT * FROM actor"
        #params = (10,)

        # Run the query
        result = run_query(connection, query, None)

        # Print the result
        for row in result:
            print(row)

    finally:
        # Close the connection
        connection.close()


#task 1
def actorPairs(actorId):
    # Create a new connection
    con = connect_to_mysql()
    # Create a cursor on the connection
    cur = con.cursor()

    # Get each genre for actorId's movies
    query = f"""select m.movie_id, mg.genre_id 
                from movie_has_genre mg, movie m, role r
                where r.actor_id = {actorId} 
                and m.movie_id = r.movie_id
                and mg.movie_id = m.movie_id
            """


    cur.execute(query)
    result = cur.fetchall()

    genres = []
    for row in result:
        genres.append(row['genre_id'])
    genres = ", ".join(str(g) for g in genres)

    movies = []
    for row in result:
        movies.append(row['movie_id'])
    movies = ", ".join(str(m) for m in movies)

    # Find actor pairs based on the specified conditions
    actor_pairs = []

    # Fetch the actors who've played only in differente genres on different movies
    query = f"""
                select r.actor_id
                from role r, movie m, movie_has_genre mg
                where r.movie_id = m.movie_id and m.movie_id = mg.movie_id 
                and r.actor_id != {actorId}
                and mg.genre_id not in ({genres})
                and m.movie_id not in ({movies})
            """
    cur.execute(query)
    other_actors = cur.fetchall()

    # Count the number of different genres each pair has acted together
    for other_actor in other_actors:
        other_actor_id = other_actor['actor_id']

        # Fetch genres of shared movies
        query = f"""
                    select distinct mg.genre_id
                    from movie m_a, movie m_b, role r_a, role r_b, movie_has_genre mg
                    where r_a.actor_id = {actorId} and r_a.movie_id = m_a.movie_id
                    and r_b.actor_id = {other_actor_id} and r_b.movie_id = m_b.movie_id
                    and m_a.movie_id = m_b.movie_id and mg.movie_id = m_a.movie_id
                """
        cur.execute(query)
        genres = cur.fetchall()
        #print(genres)
        if len(genres) >= 7:
            actor_pairs.append(other_actor_id)

    # Return the actor pairs that meet the criteria
    return actor_pairs
#=========================================================
# print("\nTASK 1")
# main1()
# print(uPdAtErAnK(10,5,'Star Wars'))
# main1()
#
#
# #task 3
#=========================================================
class utilities():

    """all movies (and corresponding genres, release year) in which actor acted"""
    def get_actorS_movies_genres_years(actor_id, connection):
        query = """
            SELECT m.movie_id, mg.genre_id, m.year
            FROM movie m, movie_has_genre mg, role r
            WHERE r.actor_id = %s
                AND r.movie_id = m.movie_id
                AND m.movie_id = mg.movie_id
        """
        params = (actor_id,)
        result = run_query(connection, query, params)
        # print("printing movies in which actor acted")
        # print(result)
        return result

    """get movies in which actor acted -> check who else acted in these movies -> return them"""
    def get_coactors(actor_id, connection):
        query = """
            SELECT DISTINCT r.movie_id
            FROM role r
            WHERE r.actor_id = %s
        """
        params = (actor_id,)
        result = list()
        for x in run_query(connection, query, params):
            result.append(x['movie_id'])

        query = """
            SELECT DISTINCT r.actor_id
            FROM role r, movie m
            WHERE r.movie_id = m.movie_id 
                AND m.movie_id IN %s
        """
        params = (result,)

        coactors = list()
        for x in run_query(connection, query, params):
            coactors.append(x['actor_id'])
        return coactors


    """get actors from later movies with same genre"""
    def get_actors_from_later_movies_same_genre(actor_id, genre_id, year, connection):
        # Step 1: Fetch movie IDs by genre
        query = """
            SELECT r.actor_id
            FROM role r, movie m, movie_has_genre mg
            WHERE r.actor_id <> %s
                AND r.movie_id = m.movie_id
                AND m.movie_id = mg.movie_id
                AND  mg.genre_id = %s
                AND m.year > %s
        
        
        """
        params = (actor_id, genre_id, year)

        possible_influenced = run_query(connection, query, params)
        response = list()
        for x in possible_influenced:
            response.append(x['actor_id'])

        return response

    def compute_transitive_closure(graph, start_node):
        closure = set()

        def dfs(node):
            if node not in closure:
                closure.add(node)
                for neighbor in graph.get(node, []):
                    dfs(neighbor)

        dfs(start_node)
        closure.remove(start_node)  # Remove the start node to avoid self-influence
        return closure

"""returns all the actors which the actor declared in parameter influenced"""
def trace_actor_influence(actor_id):
    response = list()
    connection = connect_to_mysql()
    #print(f"checking who has {actor_id} influenced...")
    coactors = utilities.get_coactors(actor_id,connection)
    #print(f"for starters this actor has {coactors} coworkers")


    actors_work = utilities.get_actorS_movies_genres_years(actor_id,connection)
    for x in actors_work:
        genre_id = x['genre_id']
        movie_id = x['movie_id']
        year = x['year']

        all_possible_others = utilities.get_actors_from_later_movies_same_genre(actor_id, genre_id, year, connection)
        for coactor in coactors:
            if coactor in all_possible_others:
                #print(f"actor {actor_id} influenced {coactor}")
                response.append(coactor)
    return response
def calculateAllDirectOrIndirectInfluencedByActor(actor_id):
    all_influenced = set()
    queue = [actor_id]

    while queue:
        current_actor = queue.pop(0)
        if current_actor not in all_influenced:
            influenced_actors = trace_actor_influence(current_actor)
            all_influenced.add(current_actor)
            queue.extend(influenced_actors)

    # Remove the original actor from the result as the question seems to imply influences on others only
    all_influenced.remove(actor_id)

    return list(all_influenced)


valorant = trace_actor_influence(49922)
print(len(valorant), valorant)
time.sleep(20)
all_influenced = calculateAllDirectOrIndirectInfluencedByActor(49922)
print(len(all_influenced), all_influenced)

