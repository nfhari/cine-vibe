
CREATE TYPE public.booking_status AS ENUM (
    'confirmed',
    'cancelled'
);

CREATE TYPE public.seat_status AS ENUM (
    'available',
    'held',
    'booked'
);

CREATE TYPE public.title_kind AS ENUM (
    'movie',
    'music',
    'comedy'
);

CREATE TABLE public.bookings (
    id integer NOT NULL,
    code character varying(16) NOT NULL,
    user_id character varying(64) NOT NULL,
    customer_name character varying(120) NOT NULL,
    customer_email character varying(200),
    show_id integer NOT NULL,
    ticket_count integer NOT NULL,
    seat_labels character varying(300) NOT NULL,
    amount numeric(10,2) NOT NULL,
    payment_ref character varying(64) NOT NULL,
    status public.booking_status NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);

CREATE SEQUENCE public.bookings_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.bookings_id_seq OWNED BY public.bookings.id;

CREATE TABLE public.ratings (
    id integer NOT NULL,
    title_id integer NOT NULL,
    user_id character varying(64) NOT NULL,
    stars integer NOT NULL,
    review character varying(500),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_rating_stars CHECK (((stars >= 1) AND (stars <= 5)))
);

CREATE SEQUENCE public.ratings_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.ratings_id_seq OWNED BY public.ratings.id;

CREATE TABLE public.show_seats (
    id integer NOT NULL,
    show_id integer NOT NULL,
    label character varying(8) NOT NULL,
    "row" character varying(3) NOT NULL,
    number integer NOT NULL,
    tier character varying(20) NOT NULL,
    status public.seat_status NOT NULL,
    held_by character varying(64),
    hold_expires_at timestamp with time zone,
    booking_id integer
);

CREATE SEQUENCE public.show_seats_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.show_seats_id_seq OWNED BY public.show_seats.id;

CREATE TABLE public.shows (
    id integer NOT NULL,
    title_id integer NOT NULL,
    venue_id integer NOT NULL,
    starts_at timestamp with time zone NOT NULL,
    screen character varying(50) NOT NULL,
    format character varying(20) NOT NULL,
    price numeric(10,2) NOT NULL,
    premium_price numeric(10,2) NOT NULL
);

CREATE SEQUENCE public.shows_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.shows_id_seq OWNED BY public.shows.id;

CREATE TABLE public.titles (
    id integer NOT NULL,
    kind public.title_kind NOT NULL,
    name character varying(200) NOT NULL,
    tagline character varying(300),
    description text,
    genres character varying(200) NOT NULL,
    language character varying(50) NOT NULL,
    duration_min integer NOT NULL,
    certificate character varying(10) NOT NULL,
    release_date date NOT NULL,
    poster_url character varying(500),
    accent character varying(40) NOT NULL,
    cast_info character varying(300)
);

CREATE SEQUENCE public.titles_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.titles_id_seq OWNED BY public.titles.id;

CREATE TABLE public.venues (
    id integer NOT NULL,
    name character varying(200) NOT NULL,
    address character varying(400) NOT NULL,
    city character varying(100) NOT NULL,
    lat double precision NOT NULL,
    lng double precision NOT NULL,
    seat_rows integer NOT NULL,
    seats_per_row integer NOT NULL
);

CREATE SEQUENCE public.venues_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;

ALTER SEQUENCE public.venues_id_seq OWNED BY public.venues.id;

ALTER TABLE ONLY public.bookings ALTER COLUMN id SET DEFAULT nextval('public.bookings_id_seq'::regclass);

ALTER TABLE ONLY public.ratings ALTER COLUMN id SET DEFAULT nextval('public.ratings_id_seq'::regclass);

ALTER TABLE ONLY public.show_seats ALTER COLUMN id SET DEFAULT nextval('public.show_seats_id_seq'::regclass);

ALTER TABLE ONLY public.shows ALTER COLUMN id SET DEFAULT nextval('public.shows_id_seq'::regclass);

ALTER TABLE ONLY public.titles ALTER COLUMN id SET DEFAULT nextval('public.titles_id_seq'::regclass);

ALTER TABLE ONLY public.venues ALTER COLUMN id SET DEFAULT nextval('public.venues_id_seq'::regclass);

ALTER TABLE ONLY public.bookings
    ADD CONSTRAINT bookings_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.ratings
    ADD CONSTRAINT ratings_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.show_seats
    ADD CONSTRAINT show_seats_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.shows
    ADD CONSTRAINT shows_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.titles
    ADD CONSTRAINT titles_pkey PRIMARY KEY (id);

ALTER TABLE ONLY public.ratings
    ADD CONSTRAINT uq_rating_user_title UNIQUE (title_id, user_id);

ALTER TABLE ONLY public.show_seats
    ADD CONSTRAINT uq_show_seat UNIQUE (show_id, label);

ALTER TABLE ONLY public.venues
    ADD CONSTRAINT venues_pkey PRIMARY KEY (id);

CREATE UNIQUE INDEX ix_bookings_code ON public.bookings USING btree (code);

CREATE INDEX ix_bookings_user_id ON public.bookings USING btree (user_id);

CREATE INDEX ix_ratings_title_id ON public.ratings USING btree (title_id);

CREATE INDEX ix_show_seats_hold ON public.show_seats USING btree (show_id, status, hold_expires_at);

CREATE INDEX ix_shows_starts_at ON public.shows USING btree (starts_at);

CREATE INDEX ix_shows_title_id ON public.shows USING btree (title_id);

CREATE INDEX ix_shows_venue_id ON public.shows USING btree (venue_id);

CREATE INDEX ix_titles_kind ON public.titles USING btree (kind);

CREATE INDEX ix_titles_name ON public.titles USING btree (name);

CREATE INDEX ix_titles_release_date ON public.titles USING btree (release_date);

CREATE INDEX ix_venues_city ON public.venues USING btree (city);

ALTER TABLE ONLY public.bookings
    ADD CONSTRAINT bookings_show_id_fkey FOREIGN KEY (show_id) REFERENCES public.shows(id);

ALTER TABLE ONLY public.ratings
    ADD CONSTRAINT ratings_title_id_fkey FOREIGN KEY (title_id) REFERENCES public.titles(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.show_seats
    ADD CONSTRAINT show_seats_booking_id_fkey FOREIGN KEY (booking_id) REFERENCES public.bookings(id) ON DELETE SET NULL;

ALTER TABLE ONLY public.show_seats
    ADD CONSTRAINT show_seats_show_id_fkey FOREIGN KEY (show_id) REFERENCES public.shows(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.shows
    ADD CONSTRAINT shows_title_id_fkey FOREIGN KEY (title_id) REFERENCES public.titles(id) ON DELETE CASCADE;

ALTER TABLE ONLY public.shows
    ADD CONSTRAINT shows_venue_id_fkey FOREIGN KEY (venue_id) REFERENCES public.venues(id) ON DELETE CASCADE;

