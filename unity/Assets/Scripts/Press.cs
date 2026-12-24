using System;
using UnityEngine;
using UnityEngine.EventSystems;

/// Réagit dès que le doigt se pose (un bouton classique attend qu'il se relève : trop lent pour tirer).
public class Press : MonoBehaviour, IPointerDownHandler
{
    public Action go;
    public void OnPointerDown(PointerEventData e) => go?.Invoke();
}
