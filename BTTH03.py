from fastapi import FastAPI, status, HTTPException, Query
from typing import Literal
from pydantic import BaseModel, Field
from collections.abc import Callable
from datetime import date


class AddRoom(BaseModel):
    code: str = Field(..., min_length=4, examples=["R105"])
    name: str = Field(..., max_length=200, examples=["Demons"])
    capacity: int = Field(..., gt=0)
    status: Literal["AVAILABLE", "IN_USE", "MAINTENANCE"] = Field(
        default="AVAILABLE",
        description="Chỉ được nhập AVAILABLE / IN_USE / MAINTENANCE",
    )


class AddBook(BaseModel):
    room_id: int = Field(...)
    class_name: str = Field(..., max_length=200)
    student_count: int = Field(..., gt=0)
    date_in: date = Field(..., examples=["2026-07-20"])
    slot: Literal["MORNING", "AFTERNOON", "EVENING"] = Field(
        default="MORNING", description="Chỉ được nhập MORNING / AFTERNOON / EVENING"
    )


rooms: list[dict[str, str | int]] = [
    {
        "id": 1,
        "code": "R101",
        "name": "Room 101",
        "capacity": 30,
        "status": "AVAILABLE",
    },
    {
        "id": 2,
        "code": "R102",
        "name": "Room 102",
        "capacity": 20,
        "status": "AVAILABLE",
    },
    {
        "id": 3,
        "code": "R103",
        "name": "Room 103",
        "capacity": 40,
        "status": "MAINTENANCE",
    },
]
room_bookings: list[dict[str, int | str]] = [
    {
        "id": 1,
        "room_id": 1,
        "class_name": "Python Basic",
        "student_count": 25,
        "date_in": "2026-07-01",
        "slot": "MORNING",
    }
]

app = FastAPI()

find_the_room: Callable[
    [list[dict[str, str | int]], int], dict[str, str | int] | None
] = lambda the_list, room_id: next(
    (room for room in the_list if room["id"] == room_id), None
)
check_the_code_has_in: Callable[[list[dict[str, str | int]], str], bool] = (
    lambda the_list, the_code_room: any(
        room["code"] == the_code_room for room in the_list
    )
)
get_the_lastest_id: Callable[[list[dict[str, str | int]]], int] = (
    lambda the_list: int(max(room["id"] for room in the_list)) + 1
)


@app.get("/rooms/filter", tags=["filter_rooms"], status_code=status.HTTP_200_OK)
async def filter_rooms(
    keyword: str = Query(None, description="Tìm keiems theo code hoặc name"),
    status: Literal["AVAILABLE", "IN_USE", "MAINTENANCE"] = Query(None, description="Cái này để dùng lọc theo trạng thái"),
    min_capacity: int = Query(None, gt=0, description="Sức chứa tối thiểu"),
) -> dict[str, str |list[dict[str, str |int]]]:
    result = [
        room for room in rooms
        if (not keyword or keyword.lower() in str(room["code"]).lower() or  keyword.lower() in str(room["name"]).lower())
        and (not status or status == str(room["status"]))
        and (not min_capacity or int(room["capacity"]) >= min_capacity)
    ]
    return {
        "message": "Danh sách đã được lọc",
        "data": result
    }

@app.get("/rooms", tags=["Get_rooms"], status_code=status.HTTP_200_OK)
async def get_all_rooms() -> dict[str, str | list[dict[str, str | int]]]:
    return {"message": "Danh sách các phòng", "data": rooms}


@app.get("/rooms/{room_id}", tags=["Get_detail_room"], status_code=status.HTTP_200_OK)
async def get_detail_room(room_id: int) -> dict[str, str | dict[str, str | int]]:
    the_detail = find_the_room(rooms, room_id)
    if the_detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lỗi Mã phòng {room_id} không tồn tại",
        )
    return {"message": "Thông tin phòng chi tiết", "data": the_detail}


@app.post("/rooms", tags=["Add_new_room"], status_code=status.HTTP_201_CREATED)
async def add_new_room(add_room: AddRoom) -> dict[str, str | dict[str, str | int]]:
    if check_the_code_has_in(rooms, add_room.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Lỗi ! Mã phòng đã tồn tại !",
        )
    rooms.append({"id": get_the_lastest_id(rooms), **add_room.model_dump()})
    return {"message": "Thêm phòng thành công", "data": rooms[-1]}


@app.delete(
    "/rooms/{room_id}", tags=["Delete_new_room"], status_code=status.HTTP_202_ACCEPTED
)
async def delete_room(room_id: int):
    the_delete_room = find_the_room(rooms, room_id)
    if the_delete_room is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lỗi ! Không tìm thấy Mã phòng {room_id}",
        )
    rooms.remove(the_delete_room)
    return {
        "message": f"Xóa phòng {room_id} thành công !",
    }


@app.put(
    "/rooms/{room_id}", tags=["Update_new_room"], status_code=status.HTTP_202_ACCEPTED
)
async def update_room(room_id: int, update_room: AddRoom) -> dict[str, str]:
    the_update_room = find_the_room(rooms, room_id)
    if the_update_room is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lỗi ! phòng {room_id} không tồn tại",
        )
    the_update_room.update(
        {
            **update_room.model_dump()
        }
    )
    return {"message": f"Cập nhật {room_id} Thành công !"}


check_is_duplicate_room: Callable[[list[dict[str, str | int]], AddBook], bool] = (
    lambda the_booking_list, thebooking: any(
        book["date_in"] == str(thebooking.date_in) and book["slot"] == thebooking.slot
        for book in the_booking_list
    )
)


@app.post(
    "/room-bookings", tags=["Create_new_book"], status_code=status.HTTP_201_CREATED
)
async def add_new_booking(new_book: AddBook) -> dict[str, str]:
    the_room_to_book = find_the_room(rooms, new_book.room_id)
    if the_room_to_book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lỗi Mã phòng {new_book.room_id} không tồn tại trong danh sách",
        )
    if int(the_room_to_book["capacity"]) <= new_book.student_count:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lỗi ! số học sinh vượt quá số lượng cho phép của 1 phòng",
        )
    if check_is_duplicate_room(room_bookings, new_book):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Lỗi ! Không thể đặt 1 phòng cùng 1 thời điểm trong 1 ngày !",
        )
    booking_data = new_book.model_dump()
    booking_data["date_in"] = str(booking_data["date_in"])
    room_bookings.append(
        {"id": get_the_lastest_id(room_bookings), **booking_data}
    )
    return {"message": "Thêm đặt phòng thành công !"}


@app.get("/room-bookings", tags=["Get_bookings"], status_code=status.HTTP_200_OK)
async def get_all_room_bookings() -> dict[str, str | list[dict[str, int | str]]]:
    return {"message": "Danh sách các phòng được thuê", "data": room_bookings}
